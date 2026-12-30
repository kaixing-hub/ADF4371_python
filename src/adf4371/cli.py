"""Command line interface for the ADF4371 driver."""

import argparse
import re

from .device import Device
from .freqplan import FreqPlan
from .register_builder import build_registers, format_registers

_UNIT = {"ghz": 1e9, "mhz": 1e6, "khz": 1e3, "hz": 1.0}


def parse_freq(text):
    s = text.strip().lower().replace("_", "")
    m = re.fullmatch(r"([0-9eE.+-]+)\s*(ghz|mhz|khz|hz)?", s)
    if not m:
        raise argparse.ArgumentTypeError("bad frequency: %r" % (text,))
    val = float(m.group(1))
    unit = m.group(2) or "hz"
    return val * _UNIT[unit]


def _channel_for(freq_hz):
    if freq_hz < 8e9:
        return "RF8"
    if freq_hz < 16e9:
        return "RF16"
    return "RF32"


def build_parser():
    p = argparse.ArgumentParser(prog="adf", description="ADF4371 frequency synthesizer CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(q):
        q.add_argument("freq", type=parse_freq)
        q.add_argument("--channel", default=None, choices=["RF8", "RF16", "RF32"])
        q.add_argument("--power", type=int, default=5, choices=[-4, -1, 2, 5])
        q.add_argument("--ref", type=parse_freq, default=100e6)
        q.add_argument("--r", type=int, default=1)
        q.add_argument("--fractional", action="store_true")

    q = sub.add_parser("plan", help="compute and print the plan/registers (offline)")
    common(q)

    q = sub.add_parser("set", help="apply a frequency through a transport")
    common(q)
    q.add_argument("--transport", default="dummy", choices=["dummy", "ft232h", "serial"])
    q.add_argument("--no-verify", action="store_true")

    q = sub.add_parser("status", help="read register 0x7C")
    q.add_argument("--transport", default="dummy", choices=["dummy", "ft232h", "serial"])
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)

    if args.cmd == "status":
        dev = Device.open(args.transport)
        try:
            st = dev.read_register(0x7C)
        finally:
            dev.close()
        print("0x7C = 0x%02X  lock_detect=%d fsm_busy=%d adc_busy=%d"
              % (st, st & 1, (st >> 1) & 1, (st >> 2) & 1))
        return 0

    ch = args.channel or _channel_for(args.freq)
    integer = False if args.fractional else None
    plan = FreqPlan.compute(args.freq, channel=ch, power_dbm=args.power,
                            ref_hz=args.ref, r=args.r, integer=integer)
    regs = build_registers(plan)

    if args.cmd == "plan":
        print(plan.summary())
        print(format_registers(regs))
        return 0

    dev = Device.open(args.transport)
    try:
        locked = dev.apply(plan, verify=not args.no_verify)
    finally:
        dev.close()
    print(plan.summary())
    print("locked=%s" % locked)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
