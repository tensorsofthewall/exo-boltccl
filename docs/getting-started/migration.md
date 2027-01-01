# Migrating from exo-tbccl

**exo-tbccl was renamed exo-boltccl**, and the rename is complete: the distribution, the Python import package, the c10d backend or exo communicator name and every environment variable now use the BoltCCL names, with no aliases. There is nothing to configure back: update the names once.

| Was | Is |
|---|---|
| distribution `exo-tbccl` | `exo-boltccl` |
| `import exo_tbccl` | `import exo_boltccl` |
| `TBCCL_*` and adapter variables (for example `VLLM_TBCCL_*`) | `BOLTCCL_*` and `VLLM_BOLTCCL_*` |

Uninstall the old distribution before installing the new one (`python -m pip uninstall exo-tbccl`). Old environment variables are **ignored**, not translated; in particular a leftover `TBCCL_TRANSPORT=tcp` no longer forces TCP. The core's table of renamed identifiers is [Formerly TBCCL](https://boltccl.tensorsofthewall.com/en/latest/project/formerly-tbccl.html).
