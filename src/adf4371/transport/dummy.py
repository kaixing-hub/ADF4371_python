"""In-memory dummy transport for offline tests and dry runs."""

from __future__ import annotations

from typing import Dict

from .base import Transport


class DummyTransport(Transport):
    def __init__(self, lock: bool = True):
        self.regs: Dict[int, int] = {}
        self.lock = lock
        self.write_count = 0

    def write(self, addr: int, value: int) -> None:
        self.regs[addr] = value & 0xFF
        self.write_count += 1

    def read(self, addr: int) -> int:
        if addr == 0x7C:
            return 0x01 if self.lock else 0x00
        return self.regs.get(addr, 0)

    def close(self) -> None:
        pass
