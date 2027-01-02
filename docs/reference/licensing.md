# License and third-party software

exo-boltccl is licensed under the Apache License, Version 2.0. The full text is in the `LICENSE` file at the repository root. Copyright 2026 Sandesh Bharadwaj.

Contributions are accepted under the same license (Apache-2.0, section 5).

## exo and MLX

exo-boltccl does not contain or redistribute exo source code. It is a separate package that exo imports at run time when the `MlxBoltccl` instance type is selected. The benchmark and test files that import exo modules use them as installed libraries and contain no copy of them. exo is licensed Apache-2.0; at the audited revision it has a `LICENSE` file and no `NOTICE` file.

The exo-side changes that exo-boltccl relies on (the pipeline communication seam and the runner byte exchange) are not part of this repository. They are changes to exo itself and, wherever they are published, remain under exo's Apache-2.0 license and notices.

MLX is a run-time dependency supplied by exo's environment (MIT licensed); exo-boltccl does not declare or bundle it.

## Static linking of libboltccl

The compiled extension links the installed BoltCCL C ABI static library (`BoltCCL::boltccl_c`) into itself. A wheel therefore redistributes BoltCCL code. BoltCCL and exo-boltccl are both Apache-2.0 with the same copyright holder, so the wheel's `LICENSE` file covers both and no additional notice is required for the embedded BoltCCL code. The Linux CUDA wheel also contains NVIDIA's static CUDA runtime (`libcudart_static.a`), linked into the same extension: Attachment A of the NVIDIA CUDA Toolkit licence agreement lists it as distributable and asks for no notice file, on condition that the software adds material functionality and is distributed on terms consistent with that agreement. No NVIDIA file is shipped separately.

## Notices

No third-party `NOTICE` file or license bundle is required for the package as built: it contains no third-party code. A `NOTICE` file is not provided.
