# Changelog

## 0.1.0 · release candidate

- Compare a frozen periodic plan with one terminal event per stream and slot.
- Separate missing records, explicit drops, errors and late completions.
- Report on-time FPS, pooled and per-stream latency percentiles, contiguous failure intervals and all streams tied for the lowest on-time count.
- Generate deterministic clean, skewed and incomplete inputs. Export text, JSON and CSV reports.
- Provide a strict command-line check for build and test pipelines.

The public wire format is version 1. The implementation uses one monotonic clock domain and one period and deadline per plan. See [release notes](docs/release-0.1.0.md) for compatibility and limitations.
