# EdgeStream-Bench

[中文](README.zh-CN.md) · [Quick start](docs/quickstart.md) · [Trace format and metrics](docs/metrics.md) · [Reproduce the examples](docs/reproduce.md)

**Did every stream finish its work on time?** Give EdgeStream-Bench a periodic plan and the terminal events from a run. It accounts for every planned analysis slot, even when a stream produces no records. Runs offline on Python 3.10+ with the standard library.

## Four streams completed 40 jobs. One missed eight deadlines.

This **synthetic example** schedules one job per second per stream over 10 seconds. Every job finishes within the window. Only 32 of 40 meet the 200 ms budget.

| Stream | Completed | On time | Effective FPS | Longest failure streak |
|---|---:|---:|---:|---:|
| 0 | 10 | 10 | 1.0 | 0 |
| 1 | 10 | 10 | 1.0 | 0 |
| 2 | 10 | 10 | 1.0 | 0 |
| **3** | **10** | **2** | **0.2** | **8** |
| All | 40 | 32 | 3.2 | 8 |

**FAIL** despite 4.0 completed FPS. Stream 3 started its first eight jobs 220 ms after their due times. Each job took 10 ms. Check dispatch delay and queues before spending money on a faster inference device. Timing alone cannot establish the cause.

## Try it from a source checkout

```sh
python -m edgestream_bench audit examples/skew/plan.json examples/skew/events.jsonl
```

The command prints the result and exits 0 for a valid report. Add `--check` to return 1 on a deadline failure. Bad input and I/O errors return 2. Use `python3` on systems where that selects Python 3.

In an activated, disposable virtual environment, install the local checkout and run a passing example. The build needs setuptools 77.0.3 or newer. The installed CLI has no runtime dependencies outside Python.

```sh
python -m pip install .
edgestream-bench demo runs/clean --case clean
edgestream-bench audit runs/clean/plan.json runs/clean/events.jsonl --check --out-dir runs/clean-report
```

Use fresh output directories. The report contains text, JSON, a CSV summary and a CSV of inclusive exception ranges. The `gaps` case includes a completely silent stream and a service overrun. [Five checks](docs/reproduce.md) cover the expected outputs and exit codes.

## Where it fits

Freeze the plan before collecting results. Assign a stream number and slot **before** queueing, and record times on one relative monotonic clock. A dropped log entry and a missing operation can look identical. Keep identifiers anonymous.

Use the tool to compare equivalent traces from different backends or gate a regression test. Version 0.1.0 supports a shared period and deadline. It holds recorded events in memory. It does not capture video, run inference, optimize a live scheduler or measure recognition accuracy.

[Related tools](docs/comparison.md) · [Roadmap](docs/roadmap.md) · [Release notes](docs/release-0.1.0.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT](LICENSE) · [Third-party notices](THIRD_PARTY.md)
