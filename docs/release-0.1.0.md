# EdgeStream-Bench 0.1.0 · release candidate

**Review status** · Prepared for local evaluation. No registry availability or publication date is implied.

Use a periodic plan and a JSONL event file to find which streams missed deadlines, which jobs never completed and how long each failure streak lasted. The synthetic demonstration finishes all 40 tasks while one stream meets only two of its ten deadlines.

- Requires Python 3.10 or newer. Runtime dependencies are limited to the standard library.
- Install from the local source directory with `python -m pip install .` inside an activated virtual environment.
- Run the [reproduction checks](reproduce.md). A valid audit prints a report. Add `--check` for a strict pass/fail exit code.
- Version 1 uses one clock domain, shared period and shared deadline. A missing event cannot establish whether work or telemetry was lost.
- No native camera adapters, scheduling policies, model evaluation or hardware performance claims are included.

See [changes](../CHANGELOG.md) and [planned work](roadmap.md).
