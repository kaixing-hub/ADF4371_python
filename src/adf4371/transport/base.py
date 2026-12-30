"""Abstract transport interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict, Iterable, Sequence, Tuple


class Transport(ABC):
    """Register-level access to an ADF4371."""

    @abstractmethod
    def write(self, addr: int, value: int) -> None:
        ...

    @abstractmethod
    def read(self, addr: int) -> int:
        ...

    def write_all(self, seq: Iterable[Tuple[int, int]]) -> None:
        for addr, value in seq:
            self.write(addr, value)

    def close(self) -> None:
        pass
