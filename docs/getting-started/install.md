# Installing exo-boltccl

exo-boltccl is installed into **exo's** virtual environment. exo works without it: selecting the `MlxBoltccl` instance type without the package is a clear placement error, and `exo_boltccl.is_available()` explains why. The wheel contains libboltccl (statically linked); you do not install boltccl separately.

## Which integration do I have, and which do I want?

exo-boltccl installs into the environment of an **exo that carries the BoltCCL integration**. The supported tag of [exo-fork](https://github.com/tensorsofthewall/exo-fork) is `boltccl-integration-v4`. Three earlier tags exist as history; they belong to the former distribution **exo-tbccl** (import name `exo_tbccl`) and are not usable with exo-boltccl. Read the tag of your checkout (read-only):

```sh
git -C <exo-fork checkout> describe --tags --exact-match      # boltccl-integration-v4 is the supported one; tbccl-integration-v1 to v3 are historical
```

| Tag | How the adapter gets in | Adapter | Bundled BoltCCL | Status |
|---|---|---|---|---|
| `boltccl-integration-v4` | the `boltccl` optional extra of `uv sync` (see [Install](#install)) | exo-boltccl **0.6.0** | 0.9.0 | supported; start here |
| `tbccl-integration-v3` | the `tbccl` optional extra | exo-tbccl 0.3.0 (import `exo_tbccl`) | 0.6.0 | historical, superseded |
| `tbccl-integration-v2` | the `tbccl` optional extra; its `uv.lock` pins certifi 2026.1.4 | exo-tbccl 0.3.0 (import `exo_tbccl`) | 0.6.0 | historical, superseded |
| `tbccl-integration-v1` | a manually installed wheel (see [Legacy](#legacy-the-tbccl-integration-tags-and-exo-tbccl-030)) | exo-tbccl 0.3.0 (import `exo_tbccl`) | 0.6.0 | historical |

Tags are immutable, so the historical tags keep installing exo-tbccl 0.3.0. **exo-tbccl and exo-boltccl do not share an import name and cannot be mixed**: moving a v1 to v3 environment to v4 needs `uv pip uninstall --python .venv/bin/python exo-tbccl` first (better, a fresh checkout and environment of the v4 tag). Every node must use the same integration tag and the same exo-boltccl version. The verification order after installing is in [how do I know BoltCCL is being used?](../guides/verify-active.md): integration, adapter, matching nodes, discovery, placement, then transport.

## Requirements

| | |
|---|---|
| Python | the package metadata allows 3.13 or newer; the published wheels are `cp313` only, so CPython 3.13 is the only interpreter with a validated prebuilt wheel (anything else would need a [source build](#build-from-source), which is not validated) |
| exo | the exo fork with the BoltCCL integration: `tensorsofthewall/exo-fork` at the immutable tag `boltccl-integration-v4` (upstream exo `a60b9569` plus the BoltCCL integration; the commit is recorded in `compatibility.json`) ([compatibility](../reference/compatibility.md)) |
| MLX | 0.32.x (`mlx-cuda13` extra on Linux with CUDA 13, `mlx` on macOS), from exo's own environment; validated with 0.32.0 (Linux CUDA) and the 0.32.4 development build `0e3ff3643` that an earlier upstream exo pinned on macOS |
| Tools | uv 0.13.4 or later, pip 26.2.2 or later and certifi 2026.10.19 or later (the October 2026 emSign CA removal; see the [security policy](https://boltccl.tensorsofthewall.com/en/latest/project/security-policy.html)). The wheel contains no CA bundle |
| Platforms | Linux x86-64 (CUDA, CPU) and macOS arm64 (Metal, CPU); wheels `manylinux_2_24`/`2_28` and `macosx_14_0_arm64` |
| BoltCCL | bundled: C ABI 2. The 0.6.0 wheel bundles BoltCCL 0.9.0 (a TCP-only core and, on these platforms, a native-capable core) |

## Install

### Default: the optional extra of `boltccl-integration-v4`

The immutable tag `boltccl-integration-v4` of [exo-fork](https://github.com/tensorsofthewall/exo-fork) declares `exo-boltccl` as an optional dependency (`boltccl` extra): `exo-boltccl==0.6.0`, resolved to the release wheels attached to the GitHub release [`v0.6.0`](https://github.com/tensorsofthewall/exo-boltccl/releases/tag/v0.6.0) on Linux x86-64 and macOS arm64 (and doing nothing elsewhere), with the lock recording both wheels and their hashes. The wheel bundles the native BoltCCL runtime: nothing else is installed or built, and exo works without the extra.

```sh
git clone --depth 1 --branch boltccl-integration-v4 https://github.com/tensorsofthewall/exo-fork.git
cd exo-fork && (cd dashboard && npm install && npm run build)
uv sync --no-dev --locked --extra mlx-cuda13 --extra boltccl     # Linux x86-64, CUDA 13
uv sync --no-dev --locked --extra mlx --extra boltccl            # macOS arm64, Metal
uv run --no-sync python -c "import exo_boltccl; print(exo_boltccl.__version__, exo_boltccl.core_info())"
```

Run it on **every** node. It installs exactly one extra package (`exo-boltccl 0.6.0`) compared with the same sync without `--extra boltccl`, keeps it across a repeated sync, and leaves the MLX and PyTorch pins unchanged. On macOS the first sync builds MLX from its pinned git revision (Xcode and the Metal toolchain are needed, and it takes several minutes). On any other platform (for example Linux aarch64 or Intel macOS) no adapter wheel exists, the extra installs nothing, and the diagnostic is `exo_boltccl is not installed (No module named 'exo_boltccl')`; selecting `MlxBoltccl` fails placement with `MlxBoltccl requires the optional exo-boltccl package: <that reason>`. The earlier tags were qualified on a Mac Metal host and a Linux CUDA host over Thunderbolt 4 (see [validated configurations](../project/validated-configurations.md)); no hardware run of `boltccl-integration-v4` with this wheel is recorded in that list yet.

### Installing the wheel by hand

The 0.6.0 wheels are attached to the GitHub release [`v0.6.0`](https://github.com/tensorsofthewall/exo-boltccl/releases/tag/v0.6.0). They are not published on PyPI or TestPyPI. The wheel does **not** need an editable install, and nobody has to build libboltccl or the adapter from source to use it. To put the wheel into an environment of the v4 tag that was synchronised without `--extra boltccl`, use exo's own uv environment (`.venv` in the checkout), named explicitly in each command:

```sh
# Linux x86-64:
uv pip install --python .venv/bin/python --no-deps https://github.com/tensorsofthewall/exo-boltccl/releases/download/v0.6.0/exo_boltccl-0.6.0-cp313-cp313-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl
# macOS arm64:
uv pip install --python .venv/bin/python --no-deps https://github.com/tensorsofthewall/exo-boltccl/releases/download/v0.6.0/exo_boltccl-0.6.0-cp313-cp313-macosx_14_0_arm64.whl
```

`--no-deps` keeps the installer from touching exo's MLX environment. `uv sync` is an exact sync and removes a hand-installed wheel again: synchronise with `uv sync --inexact --no-dev --extra ...` (it keeps the wheel) or reinstall it.

### Planned: PyPI

A PyPI release of exo-boltccl is planned but has not been made: `uv pip install exo-boltccl` is available only after the first PyPI publication, and this page will say so when it happens. Even then the wheel is an adapter for exo and declares no dependencies (exo comes from the fork, MLX from exo's environment): installed into an environment without them it still imports, and `exo_boltccl.is_available()` returns `(True, '')` because it checks only the native binding and the BoltCCL C ABI, so that result does not mean exo or MLX is present. It does not replace the fork tag; use the extra above. Maintainers: see [RELEASE.md](https://github.com/tensorsofthewall/exo-boltccl/blob/main/RELEASE.md).

### Legacy: the tbccl-integration tags and exo-tbccl 0.3.0

This section is history for people who still run the earlier tags. Their adapter is the **former distribution `exo-tbccl` 0.3.0** (import name `exo_tbccl`); no `exo-boltccl` 0.3.0 wheel exists. `tbccl-integration-v2` and `v3` install it through their `tbccl` extra; nothing in this repository changes them. `tbccl-integration-v1` has no extra: the wheel is installed by hand into the tag's own uv environment on **every** node.

```sh
git clone --branch tbccl-integration-v1 --depth 1 https://github.com/tensorsofthewall/exo-fork.git
cd exo-fork && (cd dashboard && npm install && npm run build)
# Linux x86-64 (CUDA 13):
uv sync --no-dev --extra mlx-cuda13
uv pip install --python .venv/bin/python --no-deps https://github.com/tensorsofthewall/exo-boltccl/releases/download/v0.3.0/exo_tbccl-0.3.0-cp313-cp313-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl
# macOS arm64 (Metal):
uv sync --no-dev --extra mlx
uv pip install --python .venv/bin/python --no-deps https://github.com/tensorsofthewall/exo-boltccl/releases/download/v0.3.0/exo_tbccl-0.3.0-cp313-cp313-macosx_14_0_arm64.whl
.venv/bin/python -c "import exo_tbccl; print(exo_tbccl.__version__)"
```

With v1, a plain `uv sync` removes the manually installed wheel: later syncs use `uv sync --inexact ...`. These tags are not supported by this release and are not validated with BoltCCL 0.9.0. To leave them, uninstall `exo-tbccl` and follow the v4 install above.

## Check

```python
import exo_boltccl
print(exo_boltccl.__version__, exo_boltccl.is_available())    # 0.6.0 (True, '')
```

`is_available()` returns `(True, "")` when the native binding loads and the bundled BoltCCL C ABI matches; otherwise `(False, reason)`. Run it with exo's Python (`.venv/bin/python`), on every node.

## Build from source

For developers only: needed without a matching wheel or to change the code, and not part of installing the wheel. Build against an installed BoltCCL prefix (a [release archive](https://boltccl.tensorsofthewall.com/en/latest/getting-started/install.html) works), 0.9.0 or newer (C ABI 2):

```sh
BOLTCCL_ROOT=<boltccl prefix> uv pip install --python .venv/bin/python -e .
```

A C compiler builds the small native extension (scikit-build-core). Rebuild after editing `src/native/`.

## After upgrading BoltCCL

Because the wheel bundles BoltCCL, upgrading means installing a newer exo-boltccl wheel on **every** node. Ranks built against different wire protocols cannot connect ([BoltCCL versioning](https://boltccl.tensorsofthewall.com/en/latest/reference/versioning.html)).
