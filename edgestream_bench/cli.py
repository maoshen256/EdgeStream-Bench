"""Console entry point for the offline auditor."""

import argparse
import sys
from pathlib import Path

from . import __version__
from .audit import audit
from .demo import CASES, inputs
from .report import FORMATS, bundle
from .schema import InvalidInput, read_events, read_plan


def write_files(directory, files):
    # Only create a fresh leaf. No existing user files are ever replaced.
    directory.mkdir(parents=True, exist_ok=False)
    for name, text in files.items():
        with (directory / name).open("xb") as stream:
            stream.write(text.encode("utf-8"))


def parser():
    root = argparse.ArgumentParser(prog="edgestream-bench", allow_abbrev=False,
                                   description="Audit periodic work against a separate sampling plan.")
    root.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = root.add_subparsers(dest="action", required=True)
    gen = commands.add_parser("demo", help="write deterministic synthetic input", allow_abbrev=False)
    gen.add_argument("directory", type=Path, help="new directory for plan.json and events.jsonl")
    gen.add_argument("--case", choices=CASES, default="skew")
    run = commands.add_parser("audit", help="reconcile a plan and a JSONL trace", allow_abbrev=False)
    run.add_argument("plan", type=Path)
    run.add_argument("events", type=Path)
    run.add_argument("--format", choices=FORMATS, default="text", help="stdout format")
    run.add_argument("--out-dir", type=Path, help="also write all reports into a new directory")
    run.add_argument("--check", action="store_true", help="exit 1 if any planned slot is late or missing")
    return root


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.action == "demo":
            write_files(args.directory, inputs(args.case))
            print(f"Synthetic case: {args.case}. Wrote plan.json and events.jsonl.")
            return 0
        result = audit(read_plan(args.plan), read_events(args.events))
        if args.out_dir is not None:
            write_files(args.out_dir, bundle(result))
        sys.stdout.write(FORMATS[args.format](result))
        return int(args.check and not result["summary"]["passed"])
    except InvalidInput as exc:
        message = f"Invalid input: {exc}"
    except FileExistsError:
        message = "Output directory exists. Choose a new directory."
    except OSError as exc:
        message = f"I/O error ({type(exc).__name__}). Check inputs, permissions and free space."
    print(message, file=sys.stderr)
    return 2
