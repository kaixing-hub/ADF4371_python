"""FT232H USB-SPI transport (planned for P1; not implemented yet).

Requires pyftdi and a 3.3 V FT232H module wired to CS/SCLK/SDIO (3-wire).
"""

from __future__ import annotations


class Ft232hTransport:
    """Placeholder raised until the P1 bring-up transport is implemented."""

    def __init__(self, url: str = "ftdi://ftdi:1/1", spi_hz: int = 1_000_000):
        raise NotImplementedError(
            "FT232H transport is planned for P1; see docs/spi_protocol.md"
        )
