"""Exceptions built from BoltCCL's structured result codes (never from message text)."""


class BoltcclError(RuntimeError):
    code: int
    op: str
    detail: str
    rank: int | None
    peer: int | None

    def __init__(
        self,
        code: int,
        op: str,
        detail: str = "",
        *,
        rank: int | None = None,
        peer: int | None = None,
    ) -> None:
        self.code = code
        self.op = op
        self.detail = detail
        self.rank = rank
        self.peer = peer
        super().__init__(self._render())

    def _render(self) -> str:
        where = f"rank={self.rank} " if self.rank is not None else ""
        if self.peer is not None:
            where += f"peer={self.peer} "
        name = type(self).__name__
        tail = f": {self.detail}" if self.detail else ""
        return f"{name}: {where}op={self.op} code={self.code}{tail}"

    def with_context(self, *, rank: int | None, peer: int | None = None) -> "BoltcclError":
        self.rank = rank if rank is not None else self.rank
        self.peer = peer if peer is not None else self.peer
        self.args = (self._render(),)
        return self


class BoltcclInvalidArgumentError(BoltcclError):
    pass


class BoltcclUnsupportedError(BoltcclError):
    pass


class BoltcclResourceExhaustedError(BoltcclError):
    pass


class BoltcclAbortedError(BoltcclError):
    pass


class BoltcclTimeoutError(BoltcclError):
    pass


class BoltcclProtocolMismatchError(BoltcclError):
    pass


class BoltcclTransportError(BoltcclError):
    pass


class BoltcclDeviceError(BoltcclError):
    pass


class BoltcclInternalError(BoltcclError):
    pass


_BY_CODE: dict[int, type[BoltcclError]] = {
    1: BoltcclInvalidArgumentError,
    2: BoltcclUnsupportedError,
    3: BoltcclResourceExhaustedError,
    4: BoltcclAbortedError,
    5: BoltcclTimeoutError,
    6: BoltcclProtocolMismatchError,
    7: BoltcclTransportError,
    8: BoltcclInternalError,
    9: BoltcclDeviceError,
}


def error_for(code: int, op: str, detail: str | None = None) -> BoltcclError:
    return _BY_CODE.get(code, BoltcclError)(code, op, detail or "")
