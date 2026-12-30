"""Build the ADF4371 register values for a FreqPlan."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from .freqplan import FreqPlan
from .registers import REG_MAP, RegisterMap


# Registers that are read-only (ID / revision / readback) and must not be written.
READ_ONLY = {0x04, 0x05, 0x06, 0x0C, 0x0D, 0x79, 0x7A, 0x7B, 0x7C}


def _set(regmap: RegisterMap, regs: Dict[int, int], addr: int, field: str, raw: int) -> None:
    r = regmap.register(addr)
    regs[addr] = r.set_field(regs[addr], field, raw)


def build_registers(
    plan: FreqPlan,
    regmap: Optional[RegisterMap] = None,
    dld: bool = True,
    mute_till_lock: bool = True,
) -> Dict[int, int]:
    regmap = regmap or REG_MAP
    regs: Dict[int, int] = regmap.reset_values()

    # --- init/idle words from ACE ApplyAllSettings macro -----------------
    regs[0x00] = 0x18   # SDO_ACTIVE, SDO_ACTIVE_R; SOFT_RESET=0
    regs[0x01] = 0x00

    # --- INT (16 bit) ----------------------------------------------------
    _set(regmap, regs, 0x10, "BIT_INTEGER_WORD", plan.int_word & 0xFF)
    _set(regmap, regs, 0x11, "BIT_INTEGER_WORD", (plan.int_word >> 8) & 0xFF)

    # --- FRAC1 (25 bit): 0x14..0x16, plus bit0 of 0x17 -------------------
    _set(regmap, regs, 0x14, "FRAC1WORD", plan.frac1 & 0xFF)
    _set(regmap, regs, 0x15, "FRAC1WORD", (plan.frac1 >> 8) & 0xFF)
    _set(regmap, regs, 0x16, "FRAC1WORD", (plan.frac1 >> 16) & 0xFF)
    _set(regmap, regs, 0x17, "FRAC1WORD", (plan.frac1 >> 24) & 0x01)
    # --- FRAC2 (14 bit): bits1..7 of 0x17 + bits0..6 of 0x18 -------------
    _set(regmap, regs, 0x17, "FRAC2WORD", plan.frac2 & 0x7F)
    _set(regmap, regs, 0x18, "FRAC2WORD", (plan.frac2 >> 7) & 0x7F)

    # --- MOD2 (14 bit): 0x19 + bits0..5 of 0x1A (keep bits6,7) ----------
    _set(regmap, regs, 0x19, "MOD2WORD", plan.mod2 & 0xFF)
    _set(regmap, regs, 0x1A, "MOD2WORD", (plan.mod2 >> 8) & 0x3F)

    # --- reference divider R (1..31) ------------------------------------
    _set(regmap, regs, 0x1F, "R_WORD", plan.r & 0x1F)

    # --- output divider + feedback select (0x24) ------------------------
    _set(regmap, regs, 0x24, "DIV_SEL", plan.div_sel & 0x07)
    _set(regmap, regs, 0x24, "FB_SEL", plan.fb_sel & 0x01)

    # --- output buffer 0x25 ---------------------------------------------
    _set(regmap, regs, 0x25, "RF_OUT_POWER", plan.power_code & 0x03)
    _set(regmap, regs, 0x25, "RF_EN", 1)
    _set(regmap, regs, 0x25, "X2_EN", 1 if plan.x2 else 0)
    _set(regmap, regs, 0x25, "X4_EN", 1 if plan.x4 else 0)
    _set(regmap, regs, 0x25, "MUTE_LD", 1 if mute_till_lock else 0)

    # --- doubler / quadrupler bias + band (0x70 / 0x71) ------------------
    if plan.x2:
        # keep register defaults; placeholder for a future UG table entry
        pass
    if plan.x4:
        _set(regmap, regs, 0x71, "BIAS_X4", plan.x4_bias or 0)
        _set(regmap, regs, 0x71, "BAND_SEL_X4", plan.x4_filter or 0)

    # --- AUX output: keep off -------------------------------------------
    for reg, fld in regmap.find_field("PDB_AUX"):
        _set(regmap, regs, reg.addr, fld.name, 0)

    # --- MUXOUT: route DLD to the pin (for scope/lock debugging) --------
    if dld:
        _set(regmap, regs, 0x20, "MUXOUT", 1)      # 1 = DLD
        _set(regmap, regs, 0x20, "MUXOUT_EN", 1)   # muxout pin enabled

    return regs


def write_sequence(regs: Dict[int, int]) -> List[Tuple[int, int]]:
    """Return (addr, value) pairs to write, ascending address, skip read-only."""
    return [
        (addr, regs[addr] & 0xFF)
        for addr in sorted(regs)
        if addr not in READ_ONLY and 0 <= addr <= 0xFF
    ]


def format_registers(regs: Dict[int, int]) -> str:
    lines = []
    for addr in sorted(regs):
        lines.append("0x%02X 0x%02X" % (addr, regs[addr] & 0xFF))
    return "\n".join(lines)
