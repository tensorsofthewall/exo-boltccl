# Architecture

exo-boltccl is a pipeline-parallel data plane for exo: MLX activations move between pipeline stages (Mac Metal, Linux CUDA, or CPU) over BoltCCL's stable C ABI. It is separate from exo and from BoltCCL, uses no PyTorch and no MLX C++ internals, and contains no copy of BoltCCL.

```
exo Master / placement / topology
        |
 PipelineShardMetadata
        |
   exo PipelineComm
     /          \
MlxPipelineComm   BoltcclPipelineComm   <- this package
  mx.distributed      DLPack bridge
                          |
                  BoltCCL C ABI v1 -> libboltccl
```

## Who owns what

| Project | Owns |
|---|---|
| exo | discovery, topology, placement, shard assignment, model loading, scheduling, the `PipelineComm` seam, the generic runner byte exchange |
| exo-boltccl | the MLX to BoltCCL bridge, the C ABI binding, `BoltcclPipelineComm`, typed errors |
| libboltccl | bytes, collectives, transports, memory providers, work and failure semantics |

Scope: pipeline parallelism for text generation only. Not tensor parallelism, not image or classifier-free-guidance models. BoltCCL never discovers anything ({doc}`../adr/0001-c-abi-only`).

## Layers inside exo-boltccl

- `src/native/exo_boltccl_native.c`: a CPython binding of the C ABI (`Bootstrap`, `Comm`, `Work`) plus a DLPack consumer. Blocking calls release the GIL; errors are built from the result code.
- `exo_boltccl/bridge.py`: `borrow(array)` evaluates an MLX array, takes a same-width unsigned view, consumes it through DLPack, maps the device to a BoltCCL memory kind and returns a `Borrow` that keeps the array, the view and the export alive.
- `exo_boltccl/group.py`: `BoltcclPipelineComm`, which tracks every in-flight transfer so a borrow outlives its Work.
- `exo_boltccl/errors.py`: the exception hierarchy keyed by result code.

## How exo uses it

1. **Placement.** `InstanceMeta.MlxBoltccl` is available only if `exo_boltccl` imports; it accepts pipeline sharding and text models, reuses `PipelineShardMetadata`, and uses one address per node.
2. **Runner.** `init_boltccl_pipeline_comm` creates the communicator; the unique id and the endpoint blobs travel through exo's runner byte exchange ({doc}`bootstrap`).
3. **Generation.** The runner threads a `CommGroup` (an `mx.distributed.Group` or a `PipelineComm`) through the pipeline layers, the prefill queue and the runner-level agreements (barrier, any, task agreement, KV-cache pressure).
4. **Lifetime boundary.** `PipelineLastLayer` calls `comm.step_complete()` right after the stage output has been evaluated; `BoltcclPipelineComm` uses it to recycle receive destinations when reuse is enabled (a no-op for `MlxPipelineComm`).
5. **Shutdown.** The engine releases the communicator before model state is destroyed.

## Where this sits

The runtime below this adapter is described in BoltCCL's [architecture](https://boltccl.tensorsofthewall.com/en/latest/concepts/architecture.html) and [transports](https://boltccl.tensorsofthewall.com/en/latest/concepts/transports.html) pages; the Thunderbolt link that Exo's discovery and BoltCCL's transport both depend on is covered by the [link troubleshooting guide](https://boltccl.tensorsofthewall.com/en/latest/guides/thunderbolt-troubleshooting.html). This adapter adds no transport, algorithm or protocol of its own.
