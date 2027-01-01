# Native transport (experimental)

Exo-BoltCCL uses TCP everywhere unless the **experimental native RDMA transport** of BoltCCL 0.9.0 can run on both hosts. That transport needs the separately installed Thunderbolt-RDMA driver, deliberately installed **and activated** on both hosts (installing the driver never activates it), and a direct Thunderbolt cable. It is validated on one hardware pair with open issues; read the [BoltCCL native guide](https://boltccl.tensorsofthewall.com/en/latest/guides/native-verbs.html) and the [0.9.0 validation page](https://boltccl.tensorsofthewall.com/en/latest/validation/0.9.0.html) first.

## What the wheel contains

| Module | Linked against | Needs at load time |
|---|---|---|
| `exo_boltccl._native` | BoltCCL 0.9.0 without the native transport | nothing beyond MLX and the C++ runtime |
| `exo_boltccl._native_rdma` | BoltCCL 0.9.0 with the native Verbs transport | `libibverbs.so.1` (Linux) or `/usr/lib/librdma.dylib` (macOS) |

## Which one is used

1. `EXO_BOLTCCL_CORE=tcp` selects the TCP-only module; `EXO_BOLTCCL_CORE=native` requires the native one and fails at import if it or its library is missing.
2. Otherwise the native module is used when it is in the wheel **and** the system RDMA library can be loaded, and the TCP-only module in every other case. So a host without rdma-core (or a Mac without `librdma`) imports and runs exactly as the TCP-only wheel does.
3. If the native module was selected, a failure to import it is an error. It is never replaced silently.

`python -c "import exo_boltccl; print(exo_boltccl.__version__, exo_boltccl.core_info())"` prints `core` (`native` or `tcp`), `core_module` and why.

Selecting the native module does not by itself use native transport. BoltCCL's default profile uses it per communicator only when a `tbrdma*` device is published on the host, both ranks are able to, and the world has exactly two ranks; otherwise the communicator uses TCP, silently on hosts without an activated device. `BOLTCCL_TRANSPORT=tcp` forces TCP for every communicator.

## Scope

The native transport of BoltCCL 0.9.0 is experimental and was validated at the library level on one hardware pair (a Linux CUDA host with a Mac). This adapter's own native path was not separately qualified on hardware for the 0.6.0 release; TCP is the validated path for exo. Not validated: several communicators over the native link at once, more than two ranks (these use TCP), other hardware. While the driver is activated, `thunderbolt0` carries no TCP: use another network for the rendezvous and for TCP fallback, or deactivate the driver.
