# Contributing

A useful first contribution is a minimal synthetic trace that exposes an incorrect count. Explain the expected values and why they follow from the [contract](docs/metrics.md). For private issues, see [Security](SECURITY.md).

1. Keep changes focused. Preserve the standard-library runtime and stable wire format. Discuss breaking changes before implementation.
2. Use newly generated inputs. Do not submit production logs, private paths, video, credentials or customer data. Include code or documentation only if you have the right to contribute it under the [MIT license](LICENSE).
3. Add a failing test, make it pass and update both language guides if the public behavior changes. Document deliberate fixture changes and review every changed output before updating a digest.
4. Run the checks below from a clean source checkout and an activated disposable environment. Include OS family, Python version and observed results in your pull request.

```sh
python -B -S -m unittest discover -s tests -v
python -B -S -m tests.reproduce
python -m pip install .
python -I tests/verify_install.py
```

Changes to timing rules should include a missing record, a deadline boundary, an out-of-order input and a counterexample for any old behavior they replace. Reports should make conclusions traceable to individual scheduled slots.
