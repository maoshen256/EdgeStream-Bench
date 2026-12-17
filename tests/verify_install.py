"""Reproduce the release examples using only an installed CLI in a fresh directory."""

import csv
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys
import sysconfig
import tempfile

EXPECTED = "1bc4e9289d8d1ccbb35cc5c6ead991654072bd8849b624b9fc7e175a264a4db7"
CLI = Path(sysconfig.get_path("scripts")) / ("edgestream-bench.exe" if os.name == "nt" else "edgestream-bench")


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def run(base, *args, expected=0):
    env = dict(os.environ, PYTHONNOUSERSITE="1", PYTHONUTF8="1")
    env.pop("PYTHONPATH", None)
    result = subprocess.run([str(CLI), *args], cwd=base, text=True, encoding="utf-8",
                            capture_output=True, env=env, timeout=30)
    require(result.returncode == expected, f"Expected exit {expected}, got {result.returncode}")
    require("Traceback" not in result.stderr, "unexpected traceback")
    return result


def main():
    import edgestream_bench
    package = Path(edgestream_bench.__file__).resolve()
    require(package.is_relative_to(Path(sysconfig.get_path("purelib")).resolve()), "source checkout shadowed install")
    dist = importlib.metadata.distribution("edgestream-bench")
    require(dist.version == edgestream_bench.__version__ == "0.1.0", "version mismatch")
    require(not dist.requires, "unexpected runtime dependency")
    digest = hashlib.sha256()
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        require(run(root, "--version").stdout.strip() == "edgestream-bench 0.1.0", "entry point")
        for name, counts in [("clean", (40, 40, 0, 0)), ("gaps", (23, 22, 1, 17)), ("skew", (40, 32, 8, 0))]:
            run(root, "demo", name, "--case", name)
            case = root / name
            out = case / "report"
            argv = ["audit", case / "plan.json", case / "events.jsonl"]
            checked = run(root, *argv, "--check", "--out-dir", out, expected=int(name != "clean"))
            data = json.loads((out / "report.json").read_bytes())
            s = data["summary"]
            actual = tuple(s[k] for k in ("completed", "on_time", "late", "missing"))
            require(s["planned"] == 40 and actual == counts, name)
            require(checked.stdout == (out / "report.txt").read_text(encoding="utf-8"), "text mismatch")
            require(json.loads(run(root, *argv, "--format", "json").stdout) == data, "JSON mismatch")
            with (out / "summary.csv").open(encoding="utf-8", newline="") as stream:
                require(len(list(csv.DictReader(stream))) == 5, "summary CSV")
            if name == "skew":
                lane = data["channels"][3]
                require(data["slowest_channels"] == [3] and lane["late_start"] == 8 and
                        lane["effective_fps"] == 0.2 and s["completed_fps"] == 4, "skew result")
            if name == "gaps":
                require(s["late_work"] == 1 and s["no_record"] == 15 and
                        data["channels"][2]["longest_missing"] == 10, "silent stream")
            files = sorted([case / "events.jsonl", case / "plan.json", *out.iterdir()], key=lambda f: f.name)
            require(len(files) == 6, "unexpected output count")
            for f in files:
                line = f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {name}/{f.name}\n"
                digest.update(line.encode("ascii"))
            print(name, *counts, "exit", checked.returncode)
        bad = root / "invalid.jsonl"
        bad.write_bytes(b'{"not_a_slot":"synthetic-sentinel"}\n')
        err = run(root, "audit", "clean/plan.json", bad, "--out-dir", "invalid-report", expected=2)
        require("synthetic-sentinel" not in err.stderr and not err.stdout and
                not (root / "invalid-report").exists(), "bad input handling")
        print("invalid exit 2, no raw record echoed, no report written")
    require(digest.hexdigest() == EXPECTED, "synthetic file digest changed")
    print("installed CLI verified, 18 files", EXPECTED)


if __name__ == "__main__":
    main()
