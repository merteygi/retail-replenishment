import unittest

from src import eligibility, validation


class EligibilityTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(
            on_hand=1, recent_record="1", core="1", restriction="", margin_pct=25
        )
        self.rules = dict(minimum_margin=18, stock_cap=1, floor_units=3)

    def test_floor_relaxes_stock_cap_and_zero_need(self):
        self.assertEqual(eligibility.assess(self.row, 0, self.rules), (2, []))

    def test_commercial_exclusions_remain_in_force(self):
        row = dict(self.row, restriction="family", margin_pct=10)
        self.assertEqual(
            eligibility.assess(row, 0, self.rules), (0, ["family block", "low margin"])
        )


class ValidationTests(unittest.TestCase):
    def test_invalid_observation_period(self):
        with self.assertRaises(ValueError):
            validation.check_projection(10, 7, 0)

    def test_negative_warehouse_stock(self):
        with self.assertRaises(ValueError):
            validation.check_warehouse(("A", "S"), -1, {})

    def test_total_across_stores_exceeds_supply(self):
        rows = [
            dict(store=s, style="A", size="M", ask=2, send=2) for s in ("East", "West")
        ]
        with self.assertRaisesRegex(ValueError, "Supply exceeded"):
            validation.check_allocations(rows, {("A", "M"): 3})

    def test_partial_fill_is_invalid(self):
        with self.assertRaisesRegex(ValueError, "whole request"):
            validation.check_allocations(
                [dict(style="A", size="S", ask=3, send=1)], {("A", "S"): 5}
            )
