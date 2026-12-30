"""探查 ACE 插件中的 ADF4371.space 寄存器/位域结构（开发辅助，不参与运行时）。"""
import os
import xml.etree.ElementTree as ET

SPACE = os.environ.get(
    "ADF4371_SPACE",
    r"C:\ProgramData\Analog Devices\ACE\Plugins\Chip.ADF4371.1.2022.24400\content\ADF4371.space",
)


def tx(e, k):
    x = e.find(k)
    return x.text if x is not None else None


def main():
    root = ET.parse(SPACE).getroot()
    bf = {}
    for e in root.iter("BitField"):
        uid = tx(e, "UID")
        bf[uid] = {
            "name": tx(e, "Name"),
            "width": tx(e, "Width"),
            "default": tx(e, "DefaultValue"),
            "enum": {},
        }
        for en in e.iter("EnumElement"):
            bf[uid]["enum"][tx(en, "Name")] = tx(en, "Value")
    wanted = {
        0x00, 0x01, 0x10, 0x11, 0x14, 0x15, 0x16, 0x17, 0x18, 0x19, 0x1A,
        0x1B, 0x1E, 0x1F, 0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27,
        0x28, 0x2A, 0x2B, 0x36, 0x70, 0x71, 0x73, 0x7C,
    }
    for e in root.iter("Register"):
        addr = tx(e, "Address")
        try:
            a = int(addr.replace("'h", ""), 16)
        except Exception:
            continue
        if a not in wanted:
            continue
        print("=" * 20, tx(e, "Name"), hex(a), "reset", tx(e, "ResetValue"), "width", tx(e, "Width"))
        for ref in e.iter("BitFieldRef"):
            b = bf.get(tx(ref, "BF-UID"), {})
            print(
                "  ",
                b.get("name"),
                "BitOffset", tx(ref, "BitOffset"),
                "RegOffset", tx(ref, "RegOffset"),
                "SliceWidth", tx(ref, "SliceWidth"),
                "bfWidth", b.get("width"),
                "default", b.get("default"),
            )
            if b.get("enum"):
                print("      enums:", b["enum"])


if __name__ == "__main__":
    main()
