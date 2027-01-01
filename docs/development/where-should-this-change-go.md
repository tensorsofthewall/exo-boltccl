# Where should this change go?

The BoltCCL ecosystem is four repositories with strict layering. Putting a change in the right place keeps the architecture clean. **If the missing thing is generic (every adapter would want it), it belongs in boltccl. If it mentions a framework, it belongs in that framework's adapter.**

| The change is about... | It belongs in |
|---|---|
| transport, collectives, algorithms, bootstrap, the wire protocol, the C ABI, CUDA staging, Metal-shared handling, work and failure semantics, `boltccl-info`, release archives | **boltccl** |
| PyTorch `ProcessGroup` / `Work` behavior, c10d backend registration, dtype and `ReduceOp` mapping, the MPS dispatch registration, DDP behavior, the torch-boltccl wheel | **torch-boltccl** |
| the vLLM platform plugin, the device communicator, worker subclasses, the bundled c10d backend, the vllm-metal transport seam and its patch, the vllm-boltccl wheel | **vllm-boltccl** |
| the exo `MlxBoltccl` instance type, the MLX/DLPack bridge, `BoltcclPipelineComm`, typed errors, the exo-boltccl wheel | **exo-boltccl** |
| exo discovery, topology, placement, the `PipelineComm` seam, the runner byte exchange | the exo integration (the exo fork / upstream exo), not exo-boltccl |
| vLLM scheduling, the multi-node executor, worker-death detection | upstream **vLLM** |
| the vllm-metal model runner | upstream **vllm-metal** (vllm-boltccl carries one generic patch for the pipeline-transport seam) |
| `torch.distributed` internals, the MPS backend, Metal assertions | upstream **PyTorch** |
| MLX array behavior and device backends | upstream **MLX** |

## Layering rules

```text
libboltccl must not depend on any framework.
Adapters may depend on libboltccl.
Adapters must not require other adapters.
```

- A transport, algorithm, chunk-scheduling or staging change never goes into an adapter. If an adapter seems to need one, identify the missing generic libboltccl API instead.
- An adapter is not patched around a libboltccl defect: reproduce it outside the framework, fix it in boltccl as its own change, then update the adapter.
- A framework concept (a tensor type, a model name, a process-group class) never goes into boltccl.

## Examples

| Request | Where | Why |
|---|---|---|
| "all_reduce is slow for 8 MiB tensors" | **boltccl** | algorithm selection and chunking are runtime behavior |
| "Exo does not find the other node" | the exo integration or the network, not exo-boltccl | discovery is Exo's (IPv6 link-local multicast); see [discovery troubleshooting](../guides/discovery-troubleshooting.md) |
| "`MlxBoltccl` should avoid a copy of a Metal array" | this adapter (the bridge) | the DLPack bridge and the receive pool live here |
| "make `MlxBoltccl` the default backend" | the exo integration (placement), not exo-boltccl | the adapter provides `MlxBoltccl`; exo chooses the instance type |
| "a cluster-wide barrier on node join" | Exo | cluster membership is not a pipeline communication |
| "use torch-boltccl's process group here" | not allowed | adapters must not require each other (the package declares no dependencies in `pyproject.toml`) |

## What does not belong in the core runtime

An Exo, MLX, model, layer or placement concept; discovery; scheduling; and framework error types. Generic behavior that every adapter would want does go to boltccl.

## How this adapter depends on BoltCCL without depending on other adapters

The wheel contains a statically linked libboltccl reached through a small C extension over the C ABI. It does not import torch-boltccl or vllm-boltccl, and installing it installs neither. The shared contract is the C ABI version and the wire protocol version; a peer with a different wire protocol version is rejected at connect time ([versioning](https://boltccl.tensorsofthewall.com/en/latest/reference/versioning.html)). The optional extra of the Exo integration tag only installs this one package.

## Documentation

Document a feature in the repository that owns it. The ecosystem overview and the compatibility matrix live in boltccl and are linked from the adapters; do not copy them. When you change a version, an interface or a supported configuration, update that repository's `compatibility.json` and the pages that quote it in the same pull request.
