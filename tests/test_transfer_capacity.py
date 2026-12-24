"""Synthetic unit and CLI tests."""
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
import unittest

from transfer_capacity import (
    SIZE_UNITS, RATE_UNITS, DURATION_UNITS, quantity, number,
    effective_rate, duration_estimate, capacity_estimate, ceiling, rounded,
)

ROOT = Path(__file__).resolve().parents[1]


class Units(unittest.TestCase):
    def test_decimal_binary(self):
        self.assertEqual(quantity("1 GB", SIZE_UNITS, "size"), 10**9)
        self.assertEqual(quantity("1 GiB", SIZE_UNITS, "size"), 2**30)

    def test_bits_bytes(self):
        self.assertEqual(quantity("80 Mbps", RATE_UNITS, "rate"), 10**7)
        self.assertEqual(quantity("10 MB/s", RATE_UNITS, "rate"), 10**7)
        self.assertEqual(quantity("8 Mibps", RATE_UNITS, "rate"), 2**20)

    def test_fractional(self):
        self.assertEqual(quantity(".5 KiB", SIZE_UNITS, "size"), 512)
        self.assertEqual(number("0.003"), Fraction(3, 1000))

    def test_duration_units(self):
        self.assertEqual(quantity("1.5 h", DURATION_UNITS, "duration"), 5400)

    def test_reject_wrong_unit_case_or_sign(self):
        for value in ("1 kb", "1 MB/s", "-1 MB", "1e3 MB", "1. MB", "1_000 MB", "NaN MB"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                quantity(value, SIZE_UNITS, "size")

    def test_utilization_range(self):
        for utilization in (0, -1, 101):
            with self.subTest(utilization=utilization), self.assertRaises(ValueError):
                effective_rate(Fraction(100), Fraction(utilization))
        with self.assertRaises(ValueError):
            effective_rate(Fraction(0), Fraction(10))


class Estimates(unittest.TestCase):
    def test_exact_one_gb_time(self):
        result = duration_estimate(Fraction(10**9), Fraction(100*10**6, 8), Fraction(100))
        self.assertEqual(result["estimated_seconds"], "80.000")
        self.assertEqual(result["minimum_whole_seconds"], 80)

    def test_utilization_and_rounding(self):
        result = duration_estimate(Fraction(10), Fraction(3), Fraction(50))
        self.assertEqual(result["estimated_seconds"], "6.667")
        self.assertEqual(result["minimum_whole_seconds"], 7)

    def test_capacity_fraction(self):
        result = capacity_estimate(Fraction(3), Fraction(5, 2), Fraction(100))
        self.assertEqual(result["estimated_payload_bytes"], "7.500")
        self.assertEqual(result["whole_payload_bytes"], 7)

    def test_zero_duration_and_size(self):
        self.assertEqual(duration_estimate(Fraction(0), Fraction(1), Fraction(100))["minimum_whole_seconds"], 0)
        self.assertEqual(capacity_estimate(Fraction(0), Fraction(1), Fraction(100))["whole_payload_bytes"], 0)

    def test_display_rounding(self):
        self.assertEqual(rounded(Fraction(1, 2000)), "0.001")
        self.assertEqual(ceiling(Fraction(1, 100000)), 1)

    def test_cli_json_and_invalid(self):
        result = subprocess.run([sys.executable, "transfer_capacity.py", "time", "1 GB",
                                 "--rate", "100 Mbps", "--json"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["minimum_whole_seconds"], 80)
        bad = subprocess.run([sys.executable, "transfer_capacity.py", "capacity", "1 h",
                              "--rate", "0 Mbps"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2)
        self.assertIn("rate must be greater than zero", bad.stderr)

    def test_cli_text_capacity(self):
        result = subprocess.run([sys.executable, "transfer_capacity.py", "capacity", "10 min",
                                 "--rate", "8 Mbps", "--utilization", "75"],
                                 cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("whole_payload_bytes: 450000000", result.stdout)
        self.assertIn("Estimate only", result.stdout)


if __name__ == "__main__":
    unittest.main()
