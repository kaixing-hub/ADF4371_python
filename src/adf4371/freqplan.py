"""Frequency planning for the ADF4371 (EV-ADF4371SD2Z, 100 MHz on-board XO).

All inputs/outputs are integer Hz unless noted.  This module is pure Python and
entirely offline-testable.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


VCO_MIN_HZ = 4_000_000_000
VCO_MAX_HZ = 8_000_000_000
PFD_MAX_HZ = 250_000_000
INT_MAX = (1 << 16) - 1
N_MIN = 16
N_MAX = 65535
FRAC1_BITS = 25
FRAC2_BITS = 14
DEFAULT_MOD2 = (1 << FRAC2_BITS) - 1

CHANNEL_RANGE = {
    "RF8": (62.5e6, 8e9),     # 4 GHz / 64 = 62.5 MHz
    "RF16": (8e9, 16e9),
    "RF32": (16e9, 32e9),
}

POWER_CODES = {-4: 0, -1: 1, 2: 2, 5: 3}
POWER_DBM = {v: k for k, v in POWER_CODES.items()}

# DIV_SEL encoding (from ADF4371.space enum labels: Divide_by_1 .. Divide_by_64)
DIVIDER_VALUES = (1, 2, 4, 8, 16, 32, 64)
# BAND_SEL_X4 (quadrupler filter) / BIAS_X4, UG-1474 Table 1, by output GHz
X4_TABLE = (
    (18.0, 7, 3),
    (19.0, 3, 3),
    (20.5, 1, 0),
    (26.0, 0, 0),
    (float("inf"), 0, 1),
)


def _x4_table(f_out_hz: float):
    ghz = f_out_hz / 1e9
    for limit, filt, bias in X4_TABLE:
        if ghz < limit:
            return filt, bias
    return 0, 1


def _floor_log2_div(f_out_hz: float):
    """For RF8: pick the smallest divider D in {1,2,4,...,64} with 4 <= f_out*D <= 8 GHz."""
    for idx, d in enumerate(DIVIDER_VALUES):
        vco = f_out_hz * d
        if VCO_MIN_HZ <= vco <= VCO_MAX_HZ:
            return d, idx
    return None, None


@dataclass(frozen=True)
class FreqPlan:
    f_out_hz: float
    channel: str
    power_dbm: int
    power_code: int
    ref_hz: float
    r: int
    pfd_hz: float
    f_vco_hz: float
    n: float
    n_reconstructed: float
    integer_mode: bool
    int_word: int
    frac1: int
    frac2: int
    mod2: int
    divider: int
    div_sel: int
    x2: bool
    x4: bool
    x4_filter: Optional[int]
    x4_bias: Optional[int]
    fb_sel: int

    @classmethod
    def compute(
        cls,
        f_out_hz: float,
        channel: str = "RF8",
        power_dbm: int = 5,
        ref_hz: float = 100e6,
        r: int = 1,
        integer: Optional[bool] = None,
        mod2: int = DEFAULT_MOD2,
    ) -> "FreqPlan":
        channel = channel.upper()
        if channel not in CHANNEL_RANGE:
            raise ValueError("channel must be one of RF8/RF16/RF32, got %r" % (channel,))

        try:
            f_out_hz = float(f_out_hz)
        except (TypeError, ValueError):
            raise ValueError("f_out_hz must be a number")

        lo, hi = CHANNEL_RANGE[channel]
        if not (lo <= f_out_hz <= hi):
            raise ValueError(
                "%s output range is %.3f-%.3f GHz, got %.6f GHz"
                % (channel, lo / 1e9, hi / 1e9, f_out_hz / 1e9)
            )

        if power_dbm not in POWER_CODES:
            raise ValueError(
                "power_dbm must be one of %s, got %r"
                % (sorted(POWER_CODES), power_dbm)
            )
        if int(r) != r or not (1 <= int(r) <= 31):
            raise ValueError("r must be an integer in 1..31")
        r = int(r)
        if int(mod2) != mod2 or not (1 <= int(mod2) <= (1 << FRAC2_BITS) - 1):
            raise ValueError("mod2 must be an integer in 1..16383")
        mod2 = int(mod2)
        pfd_hz = float(ref_hz) / r
        if pfd_hz <= 0 or pfd_hz > PFD_MAX_HZ:
            raise ValueError(
                "PFD (%.3f MHz) must be in (0, 250 MHz]; check ref_hz/r"
                % (pfd_hz / 1e6)
            )

        if channel == "RF16":
            f_vco = f_out_hz / 2.0
            x2, x4 = True, False
            divider, div_sel = 1, 0
            x4f = x4b = None
        elif channel == "RF32":
            f_vco = f_out_hz / 4.0
            x2, x4 = False, True
            divider, div_sel = 1, 0
            x4f, x4b = _x4_table(f_out_hz)
        else:  # RF8
            divider, div_sel = _floor_log2_div(f_out_hz)
            if divider is None:
                raise ValueError(
                    "no RF8 divider gives VCO in 4-8 GHz for f_out=%.6f GHz"
                    % (f_out_hz / 1e9)
                )
            f_vco = f_out_hz * divider
            x2, x4 = False, False
            x4f = x4b = None

        if not (VCO_MIN_HZ <= f_vco <= VCO_MAX_HZ):
            raise ValueError("VCO %.6f GHz out of 4-8 GHz" % (f_vco / 1e9))

        n = f_vco / pfd_hz
        if n < N_MIN or n > N_MAX:
            raise ValueError("N=%.6f out of allowed range %d..%d" % (n, N_MIN, N_MAX))

        is_integer = abs(n - round(n)) < 1e-9
        if integer is None:
            integer = is_integer
        if integer and not is_integer:
            raise ValueError(
                "integer mode requires N integer; N=%.9f (use fractional mode)"
                % n
            )

        if integer:
            int_word = int(round(n))
            frac1 = frac2 = 0
            mod2 = DEFAULT_MOD2
        else:
            int_word = int(n // 1)
            frac = n - int_word
            scaled = frac * (1 << FRAC1_BITS)
            frac1 = int(scaled)
            rem = scaled - frac1
            frac2 = int(round(rem * mod2))
            # carry fixes
            if frac2 >= mod2:
                frac2 = 0
                frac1 += 1
            if frac1 >= (1 << FRAC1_BITS):
                frac1 = 0
                int_word += 1

        if not (1 <= int_word <= INT_MAX):
            raise ValueError("INT word %d out of 0..%d" % (int_word, INT_MAX))

        n_recon = int_word + (frac1 + frac2 / mod2) / (1 << FRAC1_BITS)

        return cls(
            f_out_hz=f_out_hz,
            channel=channel,
            power_dbm=power_dbm,
            power_code=POWER_CODES[power_dbm],
            ref_hz=float(ref_hz),
            r=r,
            pfd_hz=pfd_hz,
            f_vco_hz=f_vco,
            n=n,
            n_reconstructed=n_recon,
            integer_mode=integer,
            int_word=int_word,
            frac1=frac1,
            frac2=frac2,
            mod2=mod2,
            divider=divider,
            div_sel=div_sel,
            x2=x2,
            x4=x4,
            x4_filter=x4f,
            x4_bias=x4b,
            fb_sel=1,
        )

    def summary(self) -> str:
        return (
            "f_out=%.9f GHz  ch=%s  VCO=%.9f GHz  PFD=%.3f MHz  "
            "N=%.9f (%s) INT=%d FRAC1=%d FRAC2=%d MOD2=%d  "
            "div=%d x2=%s x4=%s  power=%+d dBm (code %d)"
            % (
                self.f_out_hz / 1e9,
                self.channel,
                self.f_vco_hz / 1e9,
                self.pfd_hz / 1e6,
                self.n,
                "integer" if self.integer_mode else "fractional",
                self.int_word,
                self.frac1,
                self.frac2,
                self.mod2,
                self.divider,
                self.x2,
                self.x4,
                self.power_dbm,
                self.power_code,
            )
        )
