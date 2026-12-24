#!/usr/bin/env python3
"""Exact unit-aware transfer estimates; no network access."""
from __future__ import annotations

import argparse
from decimal import Decimal, localcontext, ROUND_HALF_UP
from fractions import Fraction
import json
import re

VERSION = "0.1.0"

# Explicit, case-sensitive suffixes: B = bytes, b = bits.
SIZE_UNITS = {"B": 1, "kB": 1000, "MB": 1000**2, "GB": 1000**3, "TB": 1000**4,
              "KiB": 1024, "MiB": 1024**2, "GiB": 1024**3, "TiB": 1024**4}
RATE_UNITS = {"bps": Fraction(1, 8), "kbps": Fraction(1000, 8),
              "Mbps": Fraction(1000**2, 8), "Gbps": Fraction(1000**3, 8),
              "Kibps": Fraction(1024, 8), "Mibps": Fraction(1024**2, 8),
              "Gibps": Fraction(1024**3, 8)}
RATE_UNITS.update({name + "/s": Fraction(multiplier)
                   for name, multiplier in SIZE_UNITS.items()})
DURATION_UNITS = {"s": 1, "min": 60, "h": 3600, "d": 86400}
NUMBER = re.compile(r"(?:[0-9]{1,30}(?:\.[0-9]{1,15})?|\.[0-9]{1,15})")
QUANTITY = re.compile(r"((?:[0-9]{1,30}(?:\.[0-9]{1,15})?|\.[0-9]{1,15}))[ \t]*([A-Za-z/]+)")


def number(text: str) -> Fraction:
    """Parse a nonnegative, bounded decimal into an exact rational."""
    if not NUMBER.fullmatch(text):
        raise ValueError("expected a nonnegative decimal (no exponent or commas)")
    return Fraction(Decimal(text))


def quantity(text: str, units: dict, kind: str) -> Fraction:
    """Convert a quantity to the base unit using explicit suffixes."""
    result = QUANTITY.fullmatch(text.strip())
    if result is None or result[2] not in units:
        raise ValueError(f"invalid {kind}; specify a number and one of: {', '.join(units)}")
    return number(result[1]) * units[result[2]]


def effective_rate(rate: Fraction, utilization: Fraction) -> Fraction:
    """Return payload bytes/second, scaling the stated bandwidth."""
    if rate <= 0:
        raise ValueError("rate must be greater than zero")
    if not 0 < utilization <= 100:
        raise ValueError("utilization must be greater than 0 and at most 100")
    return rate * utilization / 100


def ceiling(value: Fraction) -> int:
    return -(-value.numerator // value.denominator)


def rounded(value: Fraction, places: int = 3) -> str:
    """Use decimal half-up rounding for display; calculations stay exact."""
    with localcontext() as ctx:
        ctx.prec = max(80, len(str(abs(value.numerator))) + len(str(value.denominator)) + places + 5)
        result = (Decimal(value.numerator) / Decimal(value.denominator)).quantize(
            Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP
        )
    return format(result, "f")


def duration_estimate(size: Fraction, rate: Fraction, utilization: Fraction) -> dict:
    """Calculate required seconds for an estimated payload transfer."""
    eff = effective_rate(rate, utilization)
    seconds = size / eff
    return {
        "payload_bytes": rounded(size, 3),
        "effective_bytes_per_second": rounded(eff, 3),
        "estimated_seconds": rounded(seconds, 3),
        "minimum_whole_seconds": ceiling(seconds),
        "estimated_hours": rounded(seconds / 3600, 6),
    }


def capacity_estimate(duration: Fraction, rate: Fraction, utilization: Fraction) -> dict:
    """Calculate payload capacity for an elapsed time at a stated effective rate."""
    eff = effective_rate(rate, utilization)
    capacity = duration * eff
    return {
        "duration_seconds": rounded(duration, 3),
        "effective_bytes_per_second": rounded(eff, 3),
        "estimated_payload_bytes": rounded(capacity, 3),
        "whole_payload_bytes": capacity.numerator // capacity.denominator,
        "estimated_payload_GB": rounded(capacity / 1000**3, 6),
        "estimated_payload_GiB": rounded(capacity / 1024**3, 6),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Estimate transfer duration or capacity using explicit units.")
    parser.add_argument("--version", action="version", version=VERSION)
    commands = parser.add_subparsers(dest="command", required=True)
    time_cmd = commands.add_parser("time", help="estimate elapsed time from size and rate")
    time_cmd.add_argument("size", help='payload size, e.g. "25 GB"')
    cap_cmd = commands.add_parser("capacity", help="estimate payload capacity from duration and rate")
    cap_cmd.add_argument("duration", help='time window, e.g. "30 min"')
    for command in (time_cmd, cap_cmd):
        command.add_argument("--rate", required=True, help='stated bandwidth, e.g. "100 Mbps" or "12 MB/s"')
        command.add_argument("--utilization", default="100", help="payload throughput as percentage of bandwidth (default 100)")
        command.add_argument("--json", action="store_true", help="emit JSON instead of labeled text")
    args = parser.parse_args(argv)
    try:
        rate = quantity(args.rate, RATE_UNITS, "rate")
        utilization = number(args.utilization)
        if args.command == "time":
            result = duration_estimate(quantity(args.size, SIZE_UNITS, "size"), rate, utilization)
        else:
            result = capacity_estimate(quantity(args.duration, DURATION_UNITS, "duration"), rate, utilization)
    except ValueError as error:
        parser.error(str(error))
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for key, value in result.items():
            print(f"{key}: {value}")
        print("Estimate only: constant throughput assumed; actual transfer times can differ.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
