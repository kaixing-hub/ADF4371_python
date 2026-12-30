"""Minimal offline example."""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from adf4371 import Device, FreqPlan


def main():
    plan = FreqPlan.compute(5e9)
    print(plan.summary())
    with Device.open("dummy") as dev:
        print("locked:", dev.apply(plan, settle_ms=0))


if __name__ == "__main__":
    main()
