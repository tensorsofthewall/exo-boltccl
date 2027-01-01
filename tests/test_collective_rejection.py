"""A collective that one rank refuses on its own arguments, before libboltccl hears of it, aborts the group on every rank. Otherwise the peers' copies of the
all_gather would wait for, and pair with, the refusing rank's next collective (the wrong operation into the wrong buffers). The refusal is injected by making
the bridge's borrow fail on one rank, the way an array the bridge cannot borrow (an unsupported device, private Metal storage) does."""

import subprocess
import sys

import pytest

from tests.harness import run_world


def _mlx_evaluates() -> bool:
    """An MLX build without a usable device kills its process on evaluation, so it is probed in a child process."""
    try:
        return subprocess.run([sys.executable, "-c", "import mlx.core as mx; mx.eval(mx.zeros(1))"], capture_output=True, timeout=120).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


pytestmark = pytest.mark.skipif(not _mlx_evaluates(), reason="MLX cannot evaluate on this host (no usable device)")

ADV = "127.0.0.1"


def _w_refused_all_gather(rank, world, ex, refuser):
    import mlx.core as mx

    import exo_boltccl.group as group
    from exo_boltccl._loader import native
    from exo_boltccl.errors import BoltcclError, BoltcclUnsupportedError
    from exo_boltccl.group import BoltcclPipelineComm

    comm = BoltcclPipelineComm.create(rank, world, ex, bind_host=ADV, advertise_host=ADV, timeout_ms=20000)
    try:
        assert comm.all_gather(mx.full((1, 4), float(rank + 1))).shape == (world, 4)  # healthy first
        comm.barrier()
        if rank == refuser:
            real = group.borrow

            def refuse(*a, **k):
                raise BoltcclUnsupportedError(native.BOLTCCL_UNSUPPORTED, "bridge", "injected: this array cannot be borrowed")

            group.borrow = refuse
            try:
                comm.all_gather(mx.full((1, 4), 7.0))
            except BoltcclUnsupportedError as e:
                assert "injected" in str(e), e  # the refusing rank keeps its own reason
            else:
                raise AssertionError("the refusing rank was not refused")
            finally:
                group.borrow = real
        else:
            try:
                comm.all_gather(mx.full((1, 4), 7.0))
            except BoltcclError:
                pass
            else:
                raise AssertionError("the peer's all_gather completed although a rank refused it")
        # nothing may pair with the refused call: every later collective fails on every rank
        for _ in range(2):
            try:
                comm.barrier()
            except BoltcclError:
                pass
            else:
                raise AssertionError("a collective after a refused collective completed")
        assert comm.is_aborted()
        return True
    finally:
        comm.close()


@pytest.mark.parametrize("world,refuser", [(2, 0), (2, 1), (3, 1), (4, 2)])
def test_refused_all_gather_fails_every_rank(world, refuser):
    assert all(run_world(world, _w_refused_all_gather, refuser, timeout=180))
