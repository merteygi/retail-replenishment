import csv
import tomllib
import unittest
from src.replenishment import ROOT, example, plan, propose, read, supply


class Rules(unittest.TestCase):
    def setUp(self):
        self.c = tomllib.loads((ROOT / "config.example.toml").read_text())
        self.rows = read("stores.csv")
        self.wh = read("warehouse.csv")
        self.out = {(r["store"], r["style"], r["size"]): r for r in example()}

    def test_size_run(self):
        self.assertEqual(
            [self.out["Alder", "Tempo", s]["send"] for s in ("S", "M", "L", "XL")],
            [1, 3, 1, 0],
        )
        self.assertNotIn(("Alder", "Quiet", "S"), self.out)

    def test_any_other_size(self):
        xl = self.rows[3] | dict(recent_record="1")
        self.assertEqual(propose(xl, 3, self.c)[1], 1)

    def test_blank_differs_from_zero(self):
        s = self.rows[0]
        self.assertEqual(propose(s, 4, self.c)[:2], (None, 1))
        self.assertEqual(propose(s | dict(sold="0"), 4, self.c)[:2], (0, 0))

    def test_adjacent_gates(self):
        s = self.rows[0]
        for patch in [
            dict(on_hand="1"),
            dict(recent_record="0"),
            dict(restriction="size"),
        ]:
            self.assertEqual(propose(s | patch, 3, self.c)[1], 0)
        self.assertEqual(propose(s, 0, self.c)[1], 0)

    def test_floor_and_blocks(self):
        row = next(
            r
            for r in self.rows
            if (r["store"], r["style"], r["size"]) == ("Alder", "Range", "M")
        )
        self.assertEqual(propose(row, 5, self.c)[:2], (1, 2))
        self.assertEqual(propose(row | dict(sold="2"), 5, self.c)[:2], (0, 2))
        for patch in [
            dict(margin_pct="1"),
            dict(restriction="family"),
            dict(restriction="lifecycle"),
        ]:
            self.assertEqual(propose(row | patch, 5, self.c)[1], 0)

    def test_large_request(self):
        self.assertEqual(propose(self.rows[1] | dict(sold="14"), 8, self.c)[:2], (7, 4))

    def test_online_and_queue(self):
        self.assertEqual(supply(self.wh, self.c)["Tempo", "M"], 4)
        self.assertEqual(
            [
                (r["running"], r["send"])
                for (store, style, size), r in self.out.items()
                if (style, size) == ("Tempo", "M")
            ],
            [(3, 3), (5, 0), (6, 0)],
        )

    def test_duplicates(self):
        with self.assertRaises(ValueError):
            plan(self.rows * 2, self.wh, self.c)
        with self.assertRaises(ValueError):
            supply(self.wh * 2, self.c)

    def test_example_output(self):
        self.assertEqual(len(self.out), 15)
        self.assertEqual(sum(r["send"] for r in self.out.values()), 14)
        with (ROOT / "examples" / "recommendations.csv").open() as f:
            self.assertEqual(
                list(csv.DictReader(f)),
                [
                    {k: "" if v is None else str(v) for k, v in row.items()}
                    for row in self.out.values()
                ],
            )
