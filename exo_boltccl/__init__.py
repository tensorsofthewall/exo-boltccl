"""Exo-BoltCCL (formerly exo-tbccl): BoltCCL as a heterogeneous pipeline data plane for exo (no PyTorch, no MLX C++ internals)."""

from . import _legacy_env

_legacy_env.reject_legacy_environment()  # old variable names are refused, never ignored

from . import errors
from .errors import (
    BoltcclAbortedError,
    BoltcclDeviceError,
    BoltcclError,
    BoltcclTimeoutError,
    BoltcclTransportError,
    BoltcclUnsupportedError,
)

__version__ = "0.6.0"


def core_info() -> dict:
    """Which compiled core was loaded (``core``: ``native`` or ``tcp``; ``module``; ``selection``: why). Raises ImportError when no core can be loaded."""
    from . import _loader

    return {"core": _loader.core_flavour, "module": _loader.core_module, "selection": _loader.core_selection}


def is_available() -> tuple[bool, str]:
    """(True, "") when the native binding and a compatible BoltCCL (C ABI 2) can be loaded."""
    try:
        from ._loader import native

        abi = native.abi_version()
    except Exception as e:  # noqa: BLE001 - any load failure means "unavailable"
        return False, f"{type(e).__name__}: {e}"
    if abi != native.BOLTCCL_C_ABI_VERSION:
        return False, f"BoltCCL C ABI {abi} does not match the ABI this build targets ({native.BOLTCCL_C_ABI_VERSION})"
    return True, ""


__all__ = [
    "BoltcclAbortedError",
    "BoltcclDeviceError",
    "BoltcclError",
    "BoltcclTimeoutError",
    "BoltcclTransportError",
    "BoltcclUnsupportedError",
    "core_info",
    "errors",
    "is_available",
    "__version__",
]
