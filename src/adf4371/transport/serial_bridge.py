"""MCU serial bridge transport (planned for P1; not implemented yet).

Python talks to a Pico/STM32 bridge firmware over USB serial (pyserial);
the firmware performs the 3-wire SPI transfers.
"""

from __future__ import annotations


class SerialBridgeTransport:
    """Placeholder raised until the P1 bring-up transport is implemented."""

    def __init__(self, port: str = "auto", baud: int = 115200):
        raise NotImplementedError(
            "MCU serial bridge transport is planned for P1; see docs/spi_protocol.md"
        )
