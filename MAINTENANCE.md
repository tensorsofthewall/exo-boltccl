# Maintenance

The shared maintenance policy of the BoltCCL ecosystem (branches, tag immutability, pinning, release cadence, security and correctness fixes, upstream updates, what needs physical requalification, automation and its failure categories) is [MAINTENANCE.md in boltccl](https://github.com/tensorsofthewall/boltccl/blob/main/MAINTENANCE.md); the versioning rules are in [VERSIONING.md](https://github.com/tensorsofthewall/boltccl/blob/main/VERSIONING.md). This file records only what is specific to exo-boltccl.

## Supported release

exo-boltccl 0.6.0: CPython 3.13 (the wheels are `cp313`), BoltCCL 0.9.0 bundled (minimum 0.9.0; C ABI 2), Linux x86-64 and macOS arm64, with the exo fork stack below. The current ecosystem status (all four projects and their pins) is in the [ecosystem page](https://boltccl.tensorsofthewall.com/en/latest/project/ecosystem.html), built from [`release/ecosystem.json`](https://github.com/tensorsofthewall/boltccl/blob/main/release/ecosystem.json). Documentation built from a release tag describes that release only and is not updated when other projects release.

## Pins

exo is installed from `tensorsofthewall/exo-fork` at the immutable tag `boltccl-integration-v4` (upstream exo `a60b95698ca81737d367443674dd5563cbc9559b` plus the integration; its `boltccl` extra pins `exo-boltccl==0.6.0`). The commit in `compatibility.json` is **provisional** (`provisional: true`) until the tag is created: re-record the tag's full SHA and set the field to false when tagging; `tools/check_compatibility_manifest.py` refuses a released package with a provisional pin and `tools/check_framework_pin.py --online` only warns about a missing tag while it is provisional. `tbccl-integration-v1` to `v3` are historical tags of the former exo-tbccl era (adapter `exo-tbccl` 0.3.0, import name `exo_tbccl`); they are never changed and not supported by this release. `python3 tools/check_framework_pin.py` checks the pin offline; `--online` confirms the tag and that it still descends from the recorded upstream base.

## What needs physical requalification here

Runtime sources of this repository: `src/` and `exo_boltccl/`. A change to them, to the framework pin or to the supported BoltCCL line needs physical requalification: a real exo pipeline run across the Mac and the Linux CUDA host from the public wheels and the pinned exo fork tag. Documentation, tests, CI, workflows, release metadata and GitHub Release edits do not. The full matrix is in the shared policy.

## Automation in this repository

`docs` workflow (every pull request, offline): release state, release documentation (README, homepage and installation commands against the package version), tooling tests, internal links, framework pin. `maintenance` workflow (weekly and by hand): release state, stable release surface, links, documentation hosts and the documentation build, the online framework pin. `release-preflight` workflow (by hand, with the intended tag; it checks the release documentation against that tag before anything is tagged). The `guard` job of `release-artifacts` refuses a build whose tag, version, manifest, pin or BoltCCL line disagree. `tools/check_trust_dependencies.py` (in the `docs`, `maintenance` and `release-preflight` workflows) rejects an affected certifi, uv or container pin, pip used without the hash-pinned bootstrap and any TLS-verification bypass; the build environment policy is in the shared maintenance policy. `tools/verify_public_release.py` verifies a published release from the outside, and `tools/collect_diagnostics.py` prints the environment report requested by the issue template.

## Pin integrity versus current-ecosystem consistency

`tools/check_framework_pin.py --online` reports two separate things. Release pin integrity (the immutable fork tag still resolves to the SHA recorded in `compatibility.json`) fails hard whatever the release state. Current-ecosystem consistency (this repository against `release/ecosystem.json` on boltccl `main`) fails only for the published stable version; for an unreleased candidate it is a warning that the ecosystem file has not yet been updated, and `--ecosystem-file` or `--ecosystem-ref` compares against a candidate ecosystem instead. See the [maintenance policy](https://github.com/tensorsofthewall/boltccl/blob/main/MAINTENANCE.md).
