"""Core selection (exo_boltccl/_loader.py). No hardware and no RDMA library is needed."""
from importlib import metadata

import pytest

import exo_boltccl
from exo_boltccl import _loader


def _host(monkeypatch, *, native_module, library):
    monkeypatch.setattr(_loader, "_has_module", lambda name: native_module if name == "_native_rdma" else True)
    monkeypatch.setattr(_loader, "_rdma_library_loadable", lambda: library)
    monkeypatch.delenv("EXO_BOLTCCL_CORE", raising=False)


def test_native_core_is_used_when_present_and_the_library_loads(monkeypatch):
    _host(monkeypatch, native_module=True, library=True)
    assert _loader._choose()[0] == "_native_rdma"


def test_tcp_core_without_the_rdma_library(monkeypatch):
    _host(monkeypatch, native_module=True, library=False)
    module, reason = _loader._choose()
    assert module == "_native" and "cannot be loaded" in reason


def test_tcp_core_when_the_wheel_has_no_native_module(monkeypatch):
    _host(monkeypatch, native_module=False, library=True)
    assert _loader._choose()[0] == "_native"


def test_forced_choices(monkeypatch):
    _host(monkeypatch, native_module=True, library=False)
    monkeypatch.setenv("EXO_BOLTCCL_CORE", "tcp")
    assert _loader._choose() == ("_native", "forced")
    monkeypatch.setenv("EXO_BOLTCCL_CORE", "native")
    assert _loader._choose() == ("_native_rdma", "forced")  # the import, not the choice, then fails when the library is missing
    _host(monkeypatch, native_module=False, library=True)
    monkeypatch.setenv("EXO_BOLTCCL_CORE", "native")
    with pytest.raises(ImportError, match="no native core"):
        _loader._choose()
    monkeypatch.setenv("EXO_BOLTCCL_CORE", "maybe")
    with pytest.raises(ImportError, match="must be unset"):
        _loader._choose()


def test_a_selected_native_core_that_fails_to_import_is_an_error_not_a_fallback(monkeypatch):
    monkeypatch.setattr(_loader, "_choose", lambda: ("_native_rdma", "automatic"))

    def boom(name):
        raise ImportError("libibverbs.so.1: cannot open shared object file")

    monkeypatch.setattr(_loader.importlib, "import_module", boom)
    with pytest.raises(ImportError, match="EXO_BOLTCCL_CORE=tcp"):
        _loader.load()


def test_the_loaded_core_is_reported():
    info = exo_boltccl.core_info()
    assert info["core"] in ("tcp", "native")
    assert info["module"] in ("exo_boltccl._native", "exo_boltccl._native_rdma")
    if info["module"] == "exo_boltccl._native":
        assert info["core"] == "tcp"
