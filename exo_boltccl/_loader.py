"""Loads the native binding and wires the structured-error factory. Import failures stay ImportError (exo treats them as 'backend unavailable').

A wheel can carry two compiled modules built from the same source: ``_native`` (linked against a BoltCCL without the native RDMA transport, no dependency beyond
the system C runtime) and ``_native_rdma`` (linked against a BoltCCL with the native Verbs transport, which needs ``libibverbs.so.1`` on Linux or
``/usr/lib/librdma.dylib`` on macOS at load time). Rules:

1. ``EXO_BOLTCCL_CORE=tcp`` selects ``_native``; ``EXO_BOLTCCL_CORE=native`` requires ``_native_rdma`` (a missing module or library is an ImportError).
2. Otherwise ``_native_rdma`` is used when it is in the wheel and the system RDMA library loads; otherwise ``_native``.
3. Once ``_native_rdma`` is selected, a failure to import it is raised, never replaced by ``_native``.

Whether a communicator then uses the native transport is BoltCCL's decision (a published Thunderbolt-RDMA device, two ranks, both ranks able to; otherwise TCP).
"""
import ctypes
import importlib
import importlib.util
import os
import sys

from .errors import error_for

_FORCE = "EXO_BOLTCCL_CORE"


def _rdma_library() -> str:
    return "/usr/lib/librdma.dylib" if sys.platform == "darwin" else "libibverbs.so.1"


def _rdma_library_loadable() -> bool:
    try:
        ctypes.CDLL(_rdma_library())
    except OSError:
        return False
    return True


def _has_module(name: str) -> bool:
    return importlib.util.find_spec(f"{__package__}.{name}") is not None


def _choose():
    force = os.environ.get(_FORCE, "").strip().lower()
    if force not in ("", "tcp", "native"):
        raise ImportError(f"{_FORCE} must be unset, 'tcp' or 'native', not {force!r}")
    have_native = _has_module("_native_rdma")
    if force == "native":
        if not have_native:
            raise ImportError("this exo-boltccl installation has no native core (_native_rdma): it was built without a native BoltCCL")
        return "_native_rdma", "forced"
    if force == "tcp":
        return "_native", "forced"
    if have_native and _rdma_library_loadable():
        return "_native_rdma", "automatic"
    if have_native:
        return "_native", f"automatic: {_rdma_library()} cannot be loaded on this host"
    return "_native", "automatic: this installation has no native core"


def load():
    name, reason = _choose()
    try:
        module = importlib.import_module(f"{__package__}.{name}")
    except ImportError as exc:
        if name == "_native_rdma":
            raise ImportError(f"the native core of exo-boltccl could not be imported ({exc}); set {_FORCE}=tcp to use the TCP-only core") from exc
        raise
    has_native = bool(module.core_has_native())
    if name == "_native_rdma" and not has_native:
        raise ImportError("exo_boltccl._native_rdma was not built against a BoltCCL with the native transport; the installation is inconsistent")
    return module, ("native" if has_native else "tcp"), reason


_native, core_flavour, core_selection = load()
_native.set_error_factory(error_for)

native = _native
core_module = _native.__name__
