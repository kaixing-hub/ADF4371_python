import xml.etree.ElementTree as ET

SPACE = r"C:\ProgramData\Analog Devices\ACE\Plugins\Chip.ADF4371.1.2022.24400\content\ADF4371.space"


def tx(e, k):
    x = e.find(k)
    return x.text if x is not None else None


root = ET.parse(SPACE).getroot()
for bf in root.iter("BitField"):
    name = tx(bf, "Name") or ""
    enums = list(bf.iter("EnumElement"))
    if not enums:
        continue
    if any(k in name.upper() for k in ("POWER", "DIV_SEL", "MUXOUT", "AUX", "RF_PBS", "BAND_SEL", "BIAS_")):
        print("=" * 10, name, "width", tx(bf, "Width"), "default", tx(bf, "DefaultValue"))
        for en in enums:
            print("   ", tx(en, "Name"), "->", tx(en, "SWName"), "|", tx(en, "Value"))
