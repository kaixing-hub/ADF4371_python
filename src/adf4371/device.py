"""High-level ADF4371 device API."""

import time

from .freqplan import FreqPlan
from .register_builder import build_registers, write_sequence
from .transport.base import Transport
from .transport.dummy import DummyTransport

STATUS_ADDR = 0x7C


class Device:
    def __init__(self, transport: Transport) -> None:
        self.transport = transport

    @classmethod
    def open(cls, kind: str = "dummy", **kwargs) -> "Device":
        kind = kind.lower()
        if kind == "dummy":
            return cls(DummyTransport(**kwargs))
        if kind in ("ft232h", "ftdi"):
            from .transport.ft232h import Ft232hTransport
            return cls(Ft232hTransport(**kwargs))
        if kind in ("serial", "mcu", "serial_bridge"):
            from .transport.serial_bridge import SerialBridgeTransport
            return cls(SerialBridgeTransport(**kwargs))
        raise ValueError("unknown transport: %r" % (kind,))

    def apply(self, plan, verify: bool = True, settle_ms: float = 5.0, lock_timeout_ms: float = 50.0) -> bool:
        regs = build_registers(plan)
        self.transport.write_all(write_sequence(regs))
        if settle_ms:
            time.sleep(settle_ms / 1000.0)
        if verify:
            for addr in (0x10, 0x24, 0x25):
                got = self.transport.read(addr)
                want = regs[addr]
                if got != want:
                    raise IOError("readback mismatch at 0x%02X: want 0x%02X got 0x%02X" % (addr, want, got))
        return self.lock_detect(timeout_ms=lock_timeout_ms)

    def set_frequency(self, f_out_hz, channel: str = "RF8", power_dbm: int = 5, verify: bool = True, settle_ms: float = 5.0, lock_timeout_ms: float = 50.0, **plan_kwargs) -> bool:
        plan = FreqPlan.compute(f_out_hz, channel=channel, power_dbm=power_dbm, **plan_kwargs)
        return self.apply(plan, verify=verify, settle_ms=settle_ms, lock_timeout_ms=lock_timeout_ms)

    def lock_detect(self, timeout_ms: float = 50.0) -> bool:
        deadline = time.monotonic() + timeout_ms / 1000.0
        while True:
            if self.transport.read(STATUS_ADDR) & 0x01:
                return True
            if time.monotonic() >= deadline:
                return False
            time.sleep(0.001)

    def read_register(self, addr: int) -> int:
        return self.transport.read(addr)

    def close(self) -> None:
        self.transport.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()
