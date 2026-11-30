# Linear accessibility research archive

Snapshot of the available original research artifacts, 2026-11-30. Working manuscripts are not final publications. Original ZIP bytes and loose files are retained; no experiments have been rerun. The two generalization runs are distinct archives and are both preserved. Archive contents are listed alongside each ZIP. Some older loose scripts use absolute /mnt/data paths or import adjacent scripts; preservation is not a guarantee of turnkey reproduction. Do not overwrite original outputs during reruns.

## Study map

- Paper 1: measurement estimation, system identification, matched damping, bycycle comparison, measurement retention, generalization, paired asymmetry and abbreviated refinement confirmation.
- Paper 2: symmetry validation, extrema refinement, refinement transfer, fresh-seed confirmation, relative noise, noise retraining, covariance analysis.
- Paper 3: ACF diagnostic and relative observational scale; noise experiments overlap with Paper 2.

## Source references

Source repository: https://github.com/featuregraph/featuregraph-core . Original benchmark code is on research/autoencoder-benchmark, research/oscillation-system-identification, research/bycycle-comparison, and research/oscillation-generalization. Integrated refinement merge: 23fc68dc8f4a5c2a44f1b331c16ba75c43127570. ACF implementation: https://github.com/featuregraph/state-detection/blob/main/src/state_detection/propose/propose.py (blob 8bccad693fbff78e54cbaa4888372b6cfe87bcb9). See repository index for original code and artifact links. Local reconstruction experiments are not equivalent to independently validated package runs unless specifically tested. The integrated CI artifact is separately available at https://github.com/featuregraph/featuregraph-core/actions/runs/46114335543 and expires 2027-02-26; its original bytes are not included in this snapshot.

## Verification

Run `sha256sum -c reproducibility/SHA256SUMS` from this directory. A checksum verifies byte preservation, not scientific validity. Dependency manifests and seeds are retained where available. The manuscript is provisional; no DOI or publication release is assigned. Before release, verify citations, dependency versions, source-to-result mappings, and any missing provenance. No unrelated personal files are included.
