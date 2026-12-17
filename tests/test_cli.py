import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from edgestream_bench.demo import inputs

ROOT = Path(__file__).resolve().parents[1]


class CliTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name) / "offline run"
        self.p = self.base / "plan.json"
        self.e = self.base / "events.jsonl"

    def run_cli(self, *args, code=0, optimize=False):
        flags = ["-B", "-S"] + (["-O"] if optimize else [])
        result = subprocess.run([sys.executable, *flags, "-m", "edgestream_bench", *args],
                                cwd=ROOT, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, code, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result

    def test_bundled_fixture_is_current(self):
        for name, content in inputs("skew").items():
            self.assertEqual((ROOT / "examples/skew" / name).read_bytes(), content.encode())

    def test_repeatable_outputs_and_exit_codes(self):
        self.run_cli("demo", self.base)
        dirs = [self.base / "one", self.base / "two"]
        args = ["audit", self.p, self.e]
        out = self.run_cli(*args, "--check", "--out-dir", dirs[0], code=1)
        self.assertIn("32/40", out.stdout)
        self.e.write_bytes(b"".join(reversed(self.e.read_bytes().splitlines(keepends=True))))
        self.run_cli(*args, "--out-dir", dirs[1], optimize=True)
        for file in ("summary.csv", "report.json", "exceptions.csv", "report.txt"):
            data = (dirs[0] / file).read_bytes()
            self.assertEqual(data, (dirs[1] / file).read_bytes())
            self.assertNotIn(b"\r", data)
        j = self.run_cli(*args, "--format", "json")
        self.assertEqual(json.loads(j.stdout)["slowest_channels"], [3])
        table = list(csv.DictReader(io.StringIO(self.run_cli(*args, "--format", "csv").stdout)))
        self.assertEqual(len(table), 5)
        self.assertEqual(table[0]["channel"], "ALL")
        self.assertEqual(table[4]["slowest"], "True")
        self.assertEqual(table[4]["late"], "8")

    def test_clean_case(self):
        self.run_cli("demo", self.base, "--case", "clean")
        out = self.run_cli("audit", self.p, self.e, "--check")
        self.assertIn("PASS", out.stdout)

    def test_no_overwrite(self):
        self.run_cli("demo", self.base)
        before = self.p.read_bytes()
        self.run_cli("demo", self.base, "--case", "gaps", code=2)
        self.run_cli("audit", self.p, self.e, "--out-dir", self.base, code=2)
        self.assertEqual(self.p.read_bytes(), before)

    def test_bad_input_and_no_echo(self):
        self.run_cli("demo", self.base)
        for raw in (b'{"unknown":"do-not-print-me"}', b'{"slot":1,"slot":0}',
                    b'{"status":', b'[]', b'\xff', b'\n', b'{"n":NaN}',
                    b" " * 16385, b"[" * 2000):
            self.e.write_bytes(raw)
            folder = self.base / "invalid"
            r = self.run_cli("audit", self.p, self.e, "--out-dir", folder,
                             code=2, optimize=True)
            self.assertNotIn("do-not-print-me", r.stderr)
            self.assertIn("event 1", r.stderr)
            self.assertEqual(r.stdout, "")
            self.assertFalse(folder.exists())

    def test_bad_plan_and_io(self):
        self.run_cli("audit", self.p, self.e, code=2)
        self.run_cli("demo", self.base)
        self.p.write_bytes(b'{"private":"do-not-print-me"}')
        result = self.run_cli("audit", self.p, self.e, code=2)
        self.assertNotIn("do-not-print-me", result.stderr)

    def test_no_completed_events_csv(self):
        self.run_cli("demo", self.base)
        self.e.write_bytes(b"")
        r = self.run_cli("audit", self.p, self.e, "--check", "--format", "csv", code=1)
        rows = list(csv.DictReader(io.StringIO(r.stdout)))
        self.assertEqual(rows[0]["planned"], "40")
        self.assertEqual(rows[0]["p95_ms"], "")
        self.assertTrue(all(x["slowest"] == "True" for x in rows[1:]))
