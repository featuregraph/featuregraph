# Linear accessibility: research archive (working snapshot, 2026-11-30)

This directory consolidates the research underlying *Beyond Feature Extraction: Analytical and Linear Predictive Accessibility of Physical Signal Representations* and the follow-up investigations of measurement and observational scale. It is not a software release, final manuscript, or DOI deposit.

## Source code and evidence

| Investigation | Existing source / current snapshot |
| --- | --- |
| Experiment A: measurement estimation | [benchmark](../../../benchmarks/autoencoder/benchmark.py) |
| Experiment B: system identification | [system identification](../../../benchmarks/autoencoder/system_identification.py) |
| Bycycle comparison | [bycycle comparison](../../../benchmarks/autoencoder/bycycle_comparison.py) |
| Morphology/frequency transfer and paired asymmetry | [generalization](../../../benchmarks/autoencoder/generalization.py) and [paired asymmetry](../../../benchmarks/autoencoder/asymmetry_comparison.py) |
| Integrated refinement | [validated merge commit](https://github.com/featuregraph/featuregraph-core/commit/23fc68dc8f4a5c2a44f1b331c16ba75c43127570), [CI run](https://github.com/featuregraph/featuregraph-core/actions/runs/46114335543) |
| Retention, symmetry, refinement and later diagnostics | [original experiment archives](experiments/) and [text snapshots](text-snapshots/experiments/) |
| Working manuscripts | [short paper and full record](manuscripts/) |
| ACF proposal | [state-detection source](https://github.com/featuregraph/state-detection/blob/main/src/state_detection/propose/propose.py), blob 8bccad693fbff78e54cbaa4888372b6cfe87bcb9 |

The integrated CI artifact expires 2027-02-26. The original result ZIPs, per-record CSVs, additional scripts and manuscript files from the transfer bundle were committed in e4043ef9e91e8f75d21ee6d0256db5ae305b3b1d and merged into main. See [checksum manifest](reproducibility/snapshot-SHA256SUMS). The text-snapshots directory contains copies through the document text interface, not byte-verified originals. Some scripts contain absolute paths and are not standalone. Do not treat text snapshots as a complete runnable archive.

## Paper boundaries

- Paper 1: analytical and linear predictive accessibility; A/B, independent comparison, retention and concise transfer analysis.
- Paper 2: measurement construction and predictive generalization; symmetry distortion, extrema refinement, noise interventions and covariance.
- Paper 3: observational scale; ACF period and confidence, scale selection and measurement consequences.

All studies use synthetic signals here. Original benchmark outputs must not be overwritten during reruns. Exploratory and fresh-seed experiments must be distinguished. No claim of universal linear accessibility or invariance is intended.

## Before a permanent release

1. Independently verify the committed originals against the checksum manifest, leaving text snapshots as provenance.
2. Save the integrated CI artifact before expiration and verify source commit IDs and dependency manifests.
3. Resolve absolute paths in separate reproduction wrappers without editing archived originals.
4. Review manuscripts and citation metadata; freeze a versioned GitHub release and deposit the reviewed archive on Zenodo. No release or DOI has yet been created.
