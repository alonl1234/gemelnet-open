import unittest

import gemelnet


def row(period, value, kind="קרנות השתלמות"):
    return {"REPORT_PERIOD": period, "MONTHLY_YIELD": value,
            "FUND_CLASSIFICATION": kind, "SPECIALIZATION": "מניות"}


class GemelnetTest(unittest.TestCase):
    def test_fetch_pages_until_total(self):
        data = [{"_id": i, "x": i} for i in range(5)]
        page = lambda _id, offset: {"total": 5, "records": data[offset:offset + 2]}
        self.assertEqual([r["x"] for r in gemelnet.fetch("id", page)], [0, 1, 2, 3, 4])

    def test_fetch_rejects_incomplete_download(self):
        page = lambda _id, offset: {"total": 5, "records": []}
        with self.assertRaises(RuntimeError):
            gemelnet.fetch("id", page)

    def test_compare_latest_only_and_skips_missing(self):
        rows = [row(202401, 9), row(202402, 1), row(202402, 3),
                row(202402, None), row(202402, 5, "אחר")]
        latest, picked = gemelnet.compare(rows, "MONTHLY_YIELD", "השתלמות")
        self.assertEqual(latest, 202402)
        self.assertEqual([r["MONTHLY_YIELD"] for r in picked], [3, 1])


if __name__ == "__main__":
    unittest.main()
