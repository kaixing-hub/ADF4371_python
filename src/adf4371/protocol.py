"""SPI frame encoding for the ADF4371 (3-wire, 24-bit frame).

Frame = 16-bit register address + 8-bit data, MSB first.
Read frames set the MSB of the address (0x8000).  Verify the read bit against the
datasheet / a logic-analyser capture during bring-up; writes are unaffected.
"""

from __future__ import annotations

READ_BIT = 0x8000


def _check_addr(addr: int) -> int:
    if not isinstance(addr, int) or not (0 <= addr <= 0xFFFF):
        raise ValueError("register address must be 0..0xFFFF, got %r" % (addr,))
    return addr


def encode_write(addr: int, value: int) -> bytes:
    """24-bit write frame, MSB first: addr[15:8], addr[7:0], data[7:0]."""
    addr = _check_addr(addr)
    if not (0 <= value <= 0xFF):
        raise ValueError("data must be 0..0xFF, got %r" % (value,))
    return bytes(((addr >> 8) & 0xFF, addr & 0xFF, value & 0xFF))


def encode_read(addr: int) -> bytes:
    """24-bit read frame: address MSB (0x8000) set, 8 dummy clock bits follow."""
    addr = _check_addr(addr) | READ_BIT
    return bytes(((addr >> 8) & 0xFF, addr & 0xFF, 0x00))
