"""ADF4371 register model loaded from register_map.json.

The JSON is generated from the ACE plug-in's ADF4371.space by tools/gen_regmap.py.
Field offsets here are bit offsets within each 8-bit register (RegOffset/SliceWidth
from the SPACE model).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple


MAP_PATH = Path(__file__).with_name("register_map.json")


@dataclass(frozen=True)
class EnumItem:
    value: int
    name: Optional[str]
    label: Optional[str]


@dataclass(frozen=True)
class Field:
    name: str
    offset: int
    width: int
    enum: Tuple[EnumItem, ...]

    def mask(self) -> int:
        return ((1 << self.width) - 1) << self.offset

    def get(self, reg_value: int) -> int:
        return (reg_value >> self.offset) & ((1 << self.width) - 1)

    def set(self, reg_value: int, raw: int) -> int:
        if raw < 0 or raw >= (1 << self.width):
            raise ValueError(
                "value %r out of range for field %s (%d bits)"
                % (raw, self.name, self.width)
            )
        return (reg_value & ~self.mask()) | ((raw << self.offset) & self.mask())

    def code_for(self, label: str) -> int:
        """Case-insensitive lookup of an enumeration label -> raw value."""
        needle = label.strip().lower()
        for item in self.enum:
            if (item.label or "").strip().lower() == needle:
                return item.value
            if (item.name or "").strip().lower() == needle:
                return item.value
        raise KeyError("no enum label %r on field %s" % (label, self.name))

    def label_for(self, raw: int) -> str:
        for item in self.enum:
            if item.value == raw:
                return item.label or item.name or str(raw)
        return str(raw)


@dataclass(frozen=True)
class Register:
    addr: int
    name: str
    reset: Optional[int]
    width: int
    fields: Tuple[Field, ...]

    def field(self, name: str) -> Field:
        for f in self.fields:
            if f.name == name:
                return f
        raise KeyError("register 0x%02X has no field %r" % (self.addr, name))

    def has_field(self, name: str) -> bool:
        return any(f.name == name for f in self.fields)

    def set_field(self, reg_value: int, name: str, raw: int) -> int:
        return self.field(name).set(reg_value, raw)

    def get_field(self, reg_value: int, name: str) -> int:
        return self.field(name).get(reg_value)


class RegisterMap:
    def __init__(self, registers: Iterable[Register]):
        self.registers: Dict[int, Register] = {r.addr: r for r in registers}

    def register(self, addr: int) -> Register:
        return self.registers[addr]

    def reset_values(self) -> Dict[int, int]:
        return {a: (r.reset or 0) for a, r in self.registers.items()}

    def find_field(self, name: str) -> List[Tuple[Register, Field]]:
        out = []
        for r in self.registers.values():
            for f in r.fields:
                if f.name == name:
                    out.append((r, f))
        return out


def load_register_map(path: Optional[Path] = None) -> RegisterMap:
    data = json.loads(Path(path or MAP_PATH).read_text(encoding="utf-8"))
    regs = []
    for r in data["registers"]:
        fields = tuple(
            Field(
                name=f["name"],
                offset=int(f["offset"]),
                width=int(f["width"]),
                enum=tuple(
                    EnumItem(
                        value=int(e["value"]),
                        name=e.get("name"),
                        label=e.get("label"),
                    )
                    for e in f.get("enum", [])
                ),
            )
            for f in r["fields"]
        )
        regs.append(
            Register(
                addr=int(r["addr"]),
                name=r["name"],
                reset=r.get("reset"),
                width=int(r.get("width") or 8),
                fields=fields,
            )
        )
    return RegisterMap(regs)


REG_MAP = load_register_map()
