# Release checklist

This is the maintainer checklist for releasing exo-boltccl. It contains no credentials and no machine-specific paths. The automation does the repetitive checks; the physical qualification is still a person's job. GitHub CI does not replace physical qualification.

First decide what kind of change this is: the table in [the maintenance policy](https://boltccl.tensorsofthewall.com/en/latest/development/maintenance.html#what-needs-physical-requalification) says which changes need none, a targeted run, or the full physical qualification. A documentation, test, CI or release-metadata change needs no physical run and normally needs no release at all.

## Before tagging

1. The CHANGELOG describes what changed for users in the version, with no development chronology.
2. Set the version fields in `compatibility.json` (keep `released` false until the release is published) and run `python3 tools/check_release_state.py --tag vX.Y.Z`. It checks the version against the manifest, the sources, the CHANGELOG, the ABI and wire protocol, the BoltCCL line (`--boltccl-root`) and refuses a stable tag on a release-candidate version.
3. Run the `maintenance` workflow by hand on `main`: no INTEGRITY FAILURE or RELEASE SURFACE FAILURE.
4. Run the full test matrix on every platform the manifest lists, and the documented validation for the release; record the results in the validation page for the version.
5. Physical qualification: the physical exo pipeline run across the Mac and the Linux host, from the public wheels and the pinned exo fork tag (a change to the adapter runtime, the exo integration or the framework pin needs it). Record the commands, the commit and the artifact checksums in the validation page.
6. Run the secret scan (gitleaks, pinned version) over the working tree and the history; check the security policy, license and third-party documentation.
7. Framework pin: `python3 tools/check_framework_pin.py --online` must pass (the immutable fork tag resolves to the recorded SHA). Never update a recorded SHA to make it pass. **Until the fork tag `boltccl-integration-v4` exists**, `compatibility.json` records the fork head as a provisional pin (`frameworks.exo.provisional: true`): create the tag, re-record its full SHA in `fork_revision`, and set `provisional` to false before the release; `tools/check_compatibility_manifest.py` refuses a released package with a provisional pin, and the install documentation must then be re-read against the tag.

### Release documentation

Before the tag exists, the release text is checked against the intended version. A version bump that leaves the README, the homepage or the installation commands describing the previous release must not pass.

a. Run `python3 tools/check_release_docs.py --boltccl-root <BoltCCL checkout> --tag vX.Y.Z`. It derives the version from the source and `compatibility.json` (not from the live ecosystem manifest, which is only updated after publishing) and checks the README status line, the documentation homepage, the download and tag URLs, every artifact name against `release_assets`, and the expected output of the version commands. The `release-preflight` workflow runs it too. The `boltccl` extra of the fork tag `boltccl-integration-v4` pins the wheel of this release; the historical `tbccl-integration-v1` install of the former `exo-tbccl` 0.3.0 wheel is the only release URL that the check allows to differ (`allow` in `tools/release_docs.json`), so confirm that the README, the installation page and the verification page say which version a user should see.
b. Read the installation commands of the README and the installation page once as a user would: current-version URLs, artifact names that exist in `release_assets`, and the version that the verification command should print.
c. Check that benchmark tools are described as what they are: the benchmark runner and the framework providers are part of the source of a release, not of the binary archives or wheels.
d. Review the release statements of the homepage and the README by eye. The checker confirms version numbers, not meaning.
e. Confirm that historical references stay as measured: benchmark and validation records, changelog sections and warnings about superseded releases keep the versions they describe. If a scanned page must name an older version, declare it under `allow` in `tools/release_docs.json` with the reason.
f. Updating the live ecosystem manifest after publishing (the follow-up change) does not replace this check; it runs before the tag.
g. A change that touches only documentation or release tooling needs no physical requalification of the runtime or of performance; the manual physical-qualification policy in step 5 is unchanged and applies to runtime, transport and collective changes.
h. The `stable` documentation is built from the release tag, so it carries the documentation of that release only; the current homepages, charts, troubleshooting guides and code maps appear on `stable` when the next release is tagged. Until then the README links `latest` (development documentation) for them, and says so. Do not rewrite a published release's documentation to catch up.
i. **README as a PyPI long description.** The wheel's long description is the README with relative links and images rewritten to the tagged raw and blob URLs of this repository (`tools/pypi_readme.py`, an in-tree scikit-build-core metadata provider; the override `EXO_BOLTCCL_README_REF` builds against another ref while testing). The GitHub README itself stays unchanged. The build does not check that the tag exists: create the tag before PyPI shows the page.

## Build, inspect and preflight

8. Run the `release-artifacts` workflow on the release commit, passing the intended tag as `release_tag` where the workflow has that input. The guard job refuses to build when the tag, the package version, the manifest, the framework pin or the BoltCCL line disagree. Only this workflow builds artifacts.
9. Run the `release-preflight` workflow with the intended tag. It must end with `READY`: version and manifest consistency, the pins, the tooling tests, the links, the documentation build, a free tag name, and a successful `release-artifacts` run for exactly this commit whose artifacts have the expected names, SBOMs and checksums. It publishes nothing.
10. Public-artifact smoke: install the built artifacts in a clean environment (never an editable install, never a path inside a working tree) and run the smoke check from the installation documentation.

## Tag and publish

11. Create a signed, annotated tag `vX.Y.Z` on the commit that `release-artifacts` built (see below). Release tags are immutable.
12. Create the GitHub release from the tag (a pre-release for a release candidate) with the changelog section, the artifacts, `SHA256SUMS` and the SBOMs. The release body links the installation guide, the compatibility page, the known limitations, the validation page and the current ecosystem page, and names the exact framework fork pin.
13. Publish to PyPI only after the artifacts have been inspected and the GitHub release exists, with the `publish-pypi` workflow (below). Publishing is optional and separate: the GitHub release wheels stay the installation path until the first publication, and the documentation says `uv pip install exo-boltccl` is available only after it.
14. In a follow-up change on `main`, set `released` to true (and `package.pypi_published` to true only after the first PyPI publication, together with the documentation that then says `uv pip install exo-boltccl` works).
15. In the boltccl repository, update `release/ecosystem.json` (version, tag, commit, pins) in the same release cycle and run `python3 tools/check_ecosystem_manifest.py --online`; nothing else duplicates the current ecosystem status.

## After publishing

16. `python3 tools/verify_public_release.py --download` verifies the release from the outside: the release and tag exist, the artifacts match the manifest's `release_assets`, every file matches `SHA256SUMS`, the SBOMs are attached and the attestations verify. The scheduled `maintenance` workflow repeats the metadata part every week.
17. Run the physical smoke from the public artifacts again where the checklist above required physical qualification.
18. Confirm the published documentation matches the tag. Documentation built from a tag is historical by design; the current ecosystem status lives in the BoltCCL documentation (`docs/project/ecosystem.md`, from `release/ecosystem.json`).

## Release artifacts

exo-boltccl releases a platform wheel per supported platform tuple (`manylinux_2_24`/`2_28` x86-64 and `macosx_14_0_arm64`, CPython 3.13) and **no source distribution**: the package builds only against an installed BoltCCL, so an sdist could not be installed from PyPI and a platform without a wheel gets "no matching distribution" instead of a failing build. (A source build without BoltCCL stops with a message that says so.) Every artifact is built by CI from the tagged commit, never from a maintainer's machine, and is accompanied by a SHA-256 checksum file and a software bill of materials. The wheels are a few hundred kilobytes to about 1.5 MB, far below the PyPI size limit of 100 MB.

## Publishing to PyPI

Nothing is uploaded by `release-artifacts`. The `publish-pypi` workflow is a separate, manual (`workflow_dispatch`) workflow that takes the release tag, downloads **the exact wheels and `SHA256SUMS` of that GitHub release** (nothing is rebuilt), verifies the checksums and the GitHub build attestations, refuses anything that is not exactly the manifest's `release_assets` (so no sdist and no `linux_x86_64` wheel), runs `twine check --strict` and uploads with Trusted Publishing (OIDC, job permission `id-token: write`; no API token exists anywhere). The upload job runs in the GitHub environment `pypi` (or `testpypi`), which the maintainer protects with required reviewers. It never runs on a pull request or a push.

One-time setup (maintainer; no secrets are involved):

1. On pypi.org and on test.pypi.org (separate accounts, two-factor authentication on) add a **pending publisher** for the new project name `exo-boltccl`: owner `tensorsofthewall`, repository `exo-boltccl`, workflow `publish-pypi.yml`, environment `pypi` on PyPI and `testpypi` on TestPyPI. A pending publisher reserves nothing until the first upload; the name was free on both indexes when this was prepared, so check again.
2. Create the GitHub environments `pypi` and `testpypi` in the repository settings, with required reviewers.
3. Publish to **TestPyPI first** (`index: testpypi`), then verify from a clean environment with a controlled resolution that does not let TestPyPI packages of other names in (TestPyPI is not curated):

```sh
uv venv --python 3.13 /tmp/exo-boltccl-check && uv pip install --python /tmp/exo-boltccl-check/bin/python --no-deps --index-url https://test.pypi.org/simple/ "exo-boltccl==X.Y.Z"
/tmp/exo-boltccl-check/bin/python -c "import exo_boltccl; print(exo_boltccl.__version__, exo_boltccl.is_available(), exo_boltccl.core_info())"
```

4. Run the workflow again with `index: pypi`. Confirm that the project page shows the README with working images and links, the hashes equal the release `SHA256SUMS`, and `uv pip install exo-boltccl==X.Y.Z` installs the same file as the release wheel. Only then set `package.pypi_published` to true and update the documentation (the install page and the README say "planned" until then; a test enforces it).

Rollback: a published file cannot be replaced or deleted for reuse. If a release is bad, **yank** the version on PyPI (project page, Manage, Yank: installers then skip it unless it is pinned exactly) and publish a fixed patch release; never move the tag. A mistaken TestPyPI upload is harmless and is simply superseded by a higher version. The fork's `boltccl` extra pins `exo-boltccl==X.Y.Z` from the GitHub release wheels and does not depend on PyPI.

## Software bill of materials

- Format: SPDX 2.3 JSON for each artifact.
- Tool: a CI step run on the tagged commit generates it (the Syft command line is the intended tool); the exact version is pinned in the workflow.
- Attached to: the GitHub release next to the artifact it describes, and verified after publishing.
- Scope: the contents of the artifact and its declared dependencies. For artifacts that statically link BoltCCL, the SBOM lists the linked BoltCCL version.

## Provenance

- Build provenance: GitHub artifact attestations created by the release workflow with the repository's built-in OIDC identity. No long-lived credential is required.
- Verification: `gh attestation verify <artifact> --repo <owner>/exo-boltccl`.
- Checksums: a `SHA256SUMS` file is attached to each release. Signing the checksum file is optional until a maintainer signing key is set up.
- The `release-artifacts` workflow builds the artifacts, writes the SBOMs and `SHA256SUMS`, and attests them; it is the only place artifacts are built.

## Release tag policy

- Tags that match `v*` are immutable. A released tag, for example `v0.3.0`, is never moved, deleted or re-pointed; the repository ruleset blocks it.
- A broken release is fixed by a later patch release, never by changing the existing tag or its artifacts.
- Release tags are signed annotated tags (`git tag -s`) created by a maintainer whose signing key is registered with GitHub. Commit signing is a separate matter and is not required to release.
- Pre-release tags use the same `v*` form with a SemVer pre-release suffix and follow the same immutability rule.
