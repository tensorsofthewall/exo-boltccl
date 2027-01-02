<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="branding/lockups/exo-boltccl-horizontal-dark.svg">
    <img src="branding/lockups/exo-boltccl-horizontal-light.svg" alt="exo-boltccl" height="72">
  </picture>
</h1>

[![docs](https://github.com/tensorsofthewall/exo-boltccl/actions/workflows/docs.yml/badge.svg)](https://github.com/tensorsofthewall/exo-boltccl/actions/workflows/docs.yml) [![license](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE) [![release](https://img.shields.io/github/v/release/tensorsofthewall/exo-boltccl?label=release)](https://github.com/tensorsofthewall/exo-boltccl/releases)

exo-boltccl is an optional package that lets [exo](https://github.com/exo-explore/exo) (an MLX-based distributed inference system) run **pipeline-parallel text generation** across machines of different kinds, for example a Mac with Metal and a Linux host with CUDA, with [BoltCCL](https://github.com/tensorsofthewall/boltccl) moving the activations between stages over its stable C ABI. It is separate from exo and from BoltCCL, and uses no PyTorch and no MLX C++ internals.

> **Status:** **0.6.0** (experimental). It is one of three independent adapters over BoltCCL (with [torch-boltccl](https://github.com/tensorsofthewall/torch-boltccl) and [vllm-boltccl](https://github.com/tensorsofthewall/vllm-boltccl)) and depends on neither. **exo-boltccl was formerly exo-tbccl** (BoltCCL was formerly TBCCL): the import package and names changed too; see [migrating](docs/getting-started/migration.md) before installing over an existing exo-tbccl. The wheels also carry an experimental native-RDMA-capable core, used only where the system RDMA library loads and a Thunderbolt-RDMA device is activated; TCP is the default and the validated path ([native transport](docs/guides/native-transport.md)).

## What is supported

- Running an exo pipeline (the `MlxBoltccl` instance type) over a Thunderbolt 4 link or any TCP network between a Mac (Metal), a Linux host (CUDA) or CPU hosts.
- Pipeline parallelism and text models only; not tensor parallelism and not image models. exo owns discovery, topology, placement and shard assignment; exo-boltccl only moves the activations.

```text
exo (discovery, placement)  ->  exo-boltccl (MLX bridge + BoltcclPipelineComm)  ->  libboltccl (statically linked, C ABI v2)  ->  TCP / Thunderbolt 4
```

## Supported configurations

| | Validated |
|---|---|
| Stages | Mac Metal and Linux CUDA over Thunderbolt 4 (also CPU and loopback) |
| Models | Qwen3-0.6B (two hosts, release-candidate wheels, three full start-to-shutdown cycles) and `Qwen3.8-27B-4bit` (two hosts, wire protocol 4, both pipeline orders) |
| exo | the fork [`tensorsofthewall/exo-fork`](https://github.com/tensorsofthewall/exo-fork) at the immutable tag `boltccl-integration-v4` (upstream exo `a60b9569` plus the integration). The earlier tags `tbccl-integration-v1` to `v3` are history: they target the former distribution `exo-tbccl` and do not work with this package |
| Python / MLX | CPython 3.13 (the wheels are `cp313`); MLX 0.32 from exo's own environment (CUDA 13 on Linux, Metal on macOS) |
| Platforms | Linux x86-64 (CUDA, CPU), macOS arm64 (Metal, CPU) |
| BoltCCL | C ABI 2, wire protocol 4 (bundled in the wheel) |

Optional fast paths and Metal activity policies are off by default ([fast paths](docs/concepts/fast-paths.md)). See [compatibility](docs/reference/compatibility.md), the [current ecosystem status](https://boltccl.tensorsofthewall.com/en/latest/project/ecosystem.html) (a living page), the ecosystem [compatibility matrix](https://boltccl.tensorsofthewall.com/en/latest/reference/compatibility-matrix.html) and [validated configurations](docs/project/validated-configurations.md).

## Installation

exo-boltccl needs an exo that contains the BoltCCL integration, which upstream exo does not: the immutable tag `boltccl-integration-v4` of [exo-fork](https://github.com/tensorsofthewall/exo-fork). You do not install BoltCCL or a separate libboltccl: the wheel contains the native runtime (C ABI 2; BoltCCL 0.9.0 in the 0.6.0 wheel). exo-boltccl stays an optional dependency of exo: exo works without it. Install on **every** node, in the checkout's own uv environment (Python 3.13, uv, node and Rust as for any exo source install).

The tag's `boltccl` extra pins `exo-boltccl==0.6.0` and installs the release wheel of this repository on Linux x86-64 and macOS arm64 (on any other platform it installs nothing):

```sh
git clone --depth 1 --branch boltccl-integration-v4 https://github.com/tensorsofthewall/exo-fork.git
cd exo-fork && (cd dashboard && npm install && npm run build)
# Linux x86-64 (CUDA 13):
uv sync --no-dev --locked --extra mlx-cuda13 --extra boltccl
# macOS arm64 (Metal), instead of the line above:
#   uv sync --no-dev --locked --extra mlx --extra boltccl
uv run --no-sync python -c "import exo_boltccl; print(exo_boltccl.__version__, exo_boltccl.core_info())"    # 0.6.0 and the selected core
```

**Installing the wheel by hand.** To put the 0.6.0 wheel into another environment of that tag (for example one created without `--extra boltccl`), install it from the GitHub release with `--no-deps` so that exo's MLX environment is untouched:

```sh
# Linux x86-64:
uv pip install --python .venv/bin/python --no-deps https://github.com/tensorsofthewall/exo-boltccl/releases/download/v0.6.0/exo_boltccl-0.6.0-cp313-cp313-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl
# macOS arm64:
uv pip install --python .venv/bin/python --no-deps https://github.com/tensorsofthewall/exo-boltccl/releases/download/v0.6.0/exo_boltccl-0.6.0-cp313-cp313-macosx_14_0_arm64.whl
```

A plain `uv sync` without `--extra boltccl` removes a hand-installed wheel: synchronise with `uv sync --inexact ...` or reinstall it. A PyPI release of exo-boltccl is planned; `uv pip install exo-boltccl` works only after that publication, and it would still need an exo that carries the integration. Until then the GitHub release wheels and the extra above are the only installation paths ([installing](docs/getting-started/install.md)).

**Coming from exo-tbccl (fork tags v1 to v3).** Those tags install the former distribution `exo-tbccl` (import name `exo_tbccl`), which cannot work with BoltCCL 0.9.0 and cannot be mixed with exo-boltccl. Uninstall it before moving to `boltccl-integration-v4` (`uv pip uninstall --python .venv/bin/python exo-tbccl`), preferably in a fresh checkout and environment. The historical install paths are kept under [Legacy](docs/getting-started/install.md#legacy-the-tbccl-integration-tags-and-exo-tbccl-030) and the rename in [migrating](docs/getting-started/migration.md).

**Optional check and sync helper.** The fork's `tools/setup_boltccl.py` (part of `boltccl-integration-v4`) reports with `check`, without changing anything, whether the tools are present and prints the exact `uv sync` command for your platform, `sync` runs that locked sync, and `doctor` prints the installed exo, adapter and BoltCCL runtime versions, the model directories and whether the discovery and API ports are free. It installs nothing system-wide and changes no network setting.

## Verify the installation

```sh
uv run --no-sync python -c "import exo_boltccl; print(exo_boltccl.__version__, exo_boltccl.is_available())"    # 0.6.0 (True, '')
```

`(False, reason)` says what is missing. Run it on every node.

## Quick start: a two-node pipeline

Start exo on both hosts (see [running across two hosts](docs/guides/two-host.md): on the Mac, launch exo from a live `ssh -tt` session, not from detached tmux or nohup), then select the pipeline type:

```sh
curl -X POST localhost:52415/place_instance -H 'content-type: application/json' \
  -d '{"model_id": "mlx-community/Qwen3-0.6B-8bit", "sharding": "Pipeline", "instance_meta": "MlxBoltccl", "min_nodes": 2}'
```

exo calls exo-boltccl for you; there is no separate API to learn. Confirm it is active: the instance in `GET /state` is an `MlxBoltcclInstance` and the runner logs `BoltCCL communicator ready` ([how do I know BoltCCL is being used?](docs/guides/verify-active.md)).

## Minimal example (what exo does)

```python
from exo_boltccl.group import BoltcclPipelineComm
comm = BoltcclPipelineComm.create(rank, world_size, exchange, bind_host=host, advertise_host=host)
x = comm.recv_like(template, src)      # MLX array in, MLX array out
comm.send(array, dst)
y = comm.all_gather(array)
comm.close()
```

Rank and world size come from exo's `PipelineShardMetadata`. Errors are typed exceptions built from BoltCCL's structured result codes. See the [quickstart](docs/getting-started/quickstart.md).

## Documentation

Hosted documentation: https://boltccl.tensorsofthewall.com/projects/exo/ (`stable` is the latest final release, numbered versions are earlier releases, and `latest` is development documentation built from `main`). Build it locally with `make docs`. Start with [getting started](docs/getting-started/index.md), [running across two hosts](docs/guides/two-host.md), [discovery troubleshooting](docs/guides/discovery-troubleshooting.md) and [known limitations](docs/project/limitations.md).

Questions, feedback and what to include in a report: [getting help](https://boltccl.tensorsofthewall.com/en/latest/project/getting-help.html). The projects collect [no telemetry](https://boltccl.tensorsofthewall.com/en/latest/project/privacy.html).

## Benchmarks

Run the Exo pipeline benchmarks (placement and backend verification, TTFT, TPOT, throughput, CPU cost, MlxRing against MlxBoltccl) on your own hardware, standalone or through the BoltCCL benchmark runner: [benchmarks](docs/benchmarks/index.md). Reference measurements from one machine pair, with their limits and the exploratory results labelled, are in the [results](docs/benchmarks/results.md).

## Limitations

Pipeline sharding and text generation only; one address per node; the exo integration is a fork tag, not in upstream exo; on macOS the exo node must be started from a live session and no other program may listen on UDP port 52413 (a validated operational workaround, not a Thunderbolt requirement). See [known limitations](docs/project/limitations.md).

## Development

[MAINTENANCE.md](MAINTENANCE.md) records the maintenance policy and what needs physical requalification. `CONTRIBUTING.md` explains the workflow and `AGENTS.md` the rules for the code base; the [development documentation](docs/development/index.md) covers building, testing and where a change belongs. The [code map](docs/development/code-map.md) points to the first files for each topic, and [testing](docs/development/testing.md) says which checks need a GPU, a Mac or a Thunderbolt link (most do not). Security: `SECURITY.md`. Changes for users: `CHANGELOG.md`. Releasing: `RELEASE.md`.

## License

exo-boltccl is licensed under the Apache License, Version 2.0 (see `LICENSE`). Copyright 2026 Sandesh Bharadwaj.

## Acknowledgements

Zhaofeng Li's [tb4-rdma-enabler](https://github.com/zhaofengli/tb4-rdma-enabler) made RDMA over Thunderbolt 4 on Macs possible to try; the [macOS RDMA guide](https://boltccl.tensorsofthewall.com/projects/rdma/en/latest/MACOS_RDMA.html) documents the procedure behind the optional native transport of this adapter.

## Independence

exo-boltccl is an independent project. It is not affiliated with, sponsored by or endorsed by exo labs or the exo project. exo, MLX, CUDA, Metal and other product and company names mentioned here are trademarks of their respective owners. See [Branding and independence](docs/project/branding.md).
