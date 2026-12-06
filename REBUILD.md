# Rebuild handoff: core and linear accessibility

The current checkout builds the `featuregraph-core` distribution (`featuregraph_core` import). Historical tags and other repositories can use different package names and contracts. Start by recording `git rev-parse HEAD` and inspecting that revision's `pyproject.toml`. Do not assume a current install reproduces a historical paper.

From the repo root, in a fresh Python 3.12 venv:

```sh
python -m pip install -e . pytest build
python -m pytest tests/ -v
python -m build
```

See the README for live-data tests intentionally skipped by default. A wheel build and offline tests do not verify external dataset access or published results. Reproduce the smoothing paper using the archive and version linked in the README, not a moving branch.

## Linear accessibility study

Start at [the study inventory](artifacts/studies/linear-accessibility/README.md), then read the [benchmark protocol](benchmarks/autoencoder/README.md). Working manuscripts, experiment archives and checksum references are part of that inventory. Use the committed originals rather than text snapshots when both exist. Some later diagnostics still need portable wrappers; do not claim the full archive is one-command reproducible.

Use a separate environment with the package installed plus SciPy and scikit-learn for the benchmark scripts. Record resolved versions before running. From the repository root, check both CLIs with `--help`, then choose a new output directory outside tracked evidence:

```sh
python benchmarks/autoencoder/benchmark.py --out /path/to/new/experiment-a
python benchmarks/autoencoder/system_identification.py --out /path/to/new/experiment-b
```

These entry points simulate data; the second uses SciPy fitting. Match seeds, context, scoring windows and preprocessing to the target study; never tune on held-out results. Distinguish exploratory diagnostics, independent test results, and artifacts not rerun. Build the short manuscript from its LaTeX source after checking the figure paths and dependencies; the existence of a PDF is not verification that every preceding experiment ran. Record inputs, command line, outputs and SHA before tagging a result.

This guide documents source-checked commands, not a fresh reproduction of all experiments.
