# Compatibility

| | Value |
|---|---|
| Package version | 0.6.0 |
| Python | `requires-python` is 3.13 or newer; the published wheels are `cp313` only, and no other interpreter has a validated prebuilt wheel |
| BoltCCL | bundled and statically linked: C ABI 2, wire protocol 4. The 0.6.0 wheel bundles BoltCCL 0.9.0; the minimum BoltCCL package when building from source is 0.9.0 |
| exo | the exo integration described below |
| MLX | 0.32 (Linux CUDA 13, macOS Metal) |
| Platforms | Linux x86-64 (CUDA, CPU), macOS arm64 (Metal, CPU) |

Core transport compatibility (platforms, CUDA, world sizes, the C ABI and wire protocol) is defined by the ecosystem [compatibility matrix](https://boltccl.tensorsofthewall.com/en/latest/reference/compatibility-matrix.html). exo-boltccl depends only on exo and MLX at run time (libboltccl is bundled); it does not depend on torch-boltccl or vllm-boltccl.

## Wheels

| Wheel | Platform |
|---|---|
| `exo_boltccl-0.6.0-cp313-cp313-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl` | Linux x86-64 |
| `exo_boltccl-0.6.0-cp313-cp313-macosx_14_0_arm64.whl` | macOS 14 or newer, Apple silicon |

## The required exo

exo-boltccl needs an exo that contains four things: the `PipelineComm` protocol seam, the `MlxBoltccl` instance type and its placement rules, the generic runner byte all-gather (`RunnerByteExchange`), and the fix that keeps draining the byte-exchange inbox after the exchange completes. None is in upstream exo yet.

They are published as the maintained fork `tensorsofthewall/exo-fork` at the immutable tag `boltccl-integration-v4` (upstream exo `a60b95698ca81737d367443674dd5563cbc9559b`, 2026-11-06, plus the BoltCCL integration). The tag's commit is recorded in `compatibility.json`; it is marked provisional there until the tag is created (the recorded revision, then, is the head of the fork's release branch and is re-recorded at tagging). Install exo from the tag, never from the fork's `main` (which tracks upstream and carries the integration forward but is not the compatibility anchor).

```sh
git clone --depth 1 --branch boltccl-integration-v4 https://github.com/tensorsofthewall/exo-fork.git
```

The tag has an optional `boltccl` dependency extra that pins `exo-boltccl==0.6.0` (platform-gated release-wheel sources and a verified `uv.lock`), so that `uv sync --locked --extra mlx-cuda13 --extra boltccl` (Linux) or `--extra mlx --extra boltccl` (macOS) installs the adapter. Installing it is described in [installing](../getting-started/install.md).

**Historical integrations.** `tbccl-integration-v3`, `v2` and `v1` are immutable and remain available, but they are not supported by this release. Their adapter is the former distribution `exo-tbccl` 0.3.0 (import name `exo_tbccl`, the name before the rename to exo-boltccl); `v2` and `v3` install it through a `tbccl` extra, `v1` by hand. It cannot work with BoltCCL 0.9.0 and cannot be installed beside exo-boltccl; moving to v4 needs `exo-tbccl` uninstalled first. Their revisions and upstream bases are in `compatibility.json` under `historical_integrations`. The v1 integration was re-derived on upstream exo `75d8ad2b` (2026-10-12): the seams were ported rather than rebased mechanically over the earlier series on `21a54c5e`, because upstream had meanwhile stopped rebuilding the `Worker` on master election, moved its macOS MLX pin to a 0.32.4 development build and reworked placement, the KV prefix cache and the runner bootstrap. The integration is meant to be proposed upstream; until then the tag is the anchor.

## MLX versions

MLX changed how a Metal array is exported through DLPack between its 0.32.0 development builds and the 0.32.4 development build that the earlier fork tags pinned on macOS (`boltccl-integration-v4` pins the MLX revision `36969c09`, which has not been validated here): the older builds put the buffer's CPU-visible address in `data`, the newer ones the `id<MTLBuffer>` handle (DLPack's own convention) with the array's offset in `byte_offset`. exo-boltccl 0.2 era code read the handle as an address, which crashed the ranks with SIGSEGV/SIGBUS. The bridge now establishes the convention once per process with an exact-content probe and refuses an export it cannot interpret; it works with both. Validated: macOS MLX `0.32.4.dev20261013+0e3ff3643` (the pin of the earlier fork tags) and `0.32.0.dev20261004+cc3f3e60` (an older pin), Linux CUDA MLX 0.32.0.

## Validated configurations

See [validated configurations](../project/validated-configurations.md) and [validation](../validation/0.3.0.md). The machine-readable form is `compatibility.json`; `tools/check_compatibility_manifest.py` verifies it against `pyproject.toml` and the extension's C ABI constant.
