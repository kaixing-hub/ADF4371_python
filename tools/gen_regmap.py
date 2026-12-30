"""Generate src/adf4371/register_map.json from the ACE plug-in register model.

Source: ADF4371.space (SPACE/IP-XACT-style XML shipped inside ACE).
Offline development tool; it is NOT needed at runtime.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
import xml.etree.ElementTree as ET


DEFAULT_SPACE = (
    r"C:\ProgramData\Analog Devices\ACE\Plugins\Chip.ADF4371.1.2022.24400"
    r"\content\ADF4371.space"
)


def tx(e, k):
    x = e.find(k)
    return x.text if x is not None else None


def parse_num(text):
    if text is None:
        return None
    s = text.strip()
    if s.startswith("'h") or s.startswith("'H"):
        s = s[2:]
        return int(s, 16) if re.fullmatch(r"[0-9a-fA-F]+", s) else None
    if s.startswith("'d") or s.startswith("'D"):
        s = s[2:]
        return int(s, 10) if re.fullmatch(r"[0-9]+", s) else None
    m = re.fullmatch(r"(\d+)'b([01]+)", s)
    if m:
        return int(m.group(2), 2)
    if re.fullmatch(r"-?[0-9]+", s):
        return int(s, 10)
    return None


def main():
    space = Path(os.environ.get("ADF4371_SPACE", DEFAULT_SPACE))
    if not space.exists():
        print("ERROR: space file not found: " + str(space), file=sys.stderr)
        return 1
    root = ET.parse(space).getroot()
    bitfields = {}
    for e in root.iter("BitField"):
        uid = tx(e, "UID")
        enum = []
        for en in e.iter("EnumElement"):
            enum.append({"name": tx(en, "Name"), "label": tx(en, "SWName"), "value": parse_num(tx(en, "Value"))})
        bitfields[uid] = {"name": tx(e, "Name"), "width": parse_num(tx(e, "Width")), "desc": tx(e, "Description") or "", "default": parse_num(tx(e, "DefaultValue")), "enum": enum}
    registers = []
    for e in root.iter("Register"):
        addr = parse_num(tx(e, "Address"))
        if addr is None:
            continue
        fields = []
        for ref in e.iter("BitFieldRef"):
            b = bitfields.get(tx(ref, "BF-UID"), {})
            fields.append({"name": b.get("name"), "offset": parse_num(tx(ref, "RegOffset")), "width": parse_num(tx(ref, "SliceWidth")), "enum": b.get("enum", [])})
        fields.sort(key=lambda f: (f["offset"] is None, f["offset"] or 0))
        registers.append({"addr": addr, "name": tx(e, "Name"), "reset": parse_num(tx(e, "ResetValue")), "width": parse_num(tx(e, "Width")), "fields": fields})
    registers.sort(key=lambda r: r["addr"])
    out = {"source": space.name, "generated_by": "tools/gen_regmap.py", "registers": registers}
    dest = Path(__file__).resolve().parent.parent / "src" / "adf4371" / "register_map.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote", dest, len(registers))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
