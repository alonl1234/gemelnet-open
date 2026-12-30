import unittest

import build


def snapshot(count, period=202611):
    return {"periods": dict.fromkeys(build.SOURCES, period),
            "funds": [{"source": s} for s in build.SOURCES for _ in range(count)]}


class BuildTest(unittest.TestCase):
    def test_flows_sum_by_manager_and_month(self):
        def row(p, transfer, kind="קרנות השתלמות"):
            return {"REPORT_PERIOD": p, "INTERNAL_TRANSFERS": transfer, "TOTAL_ASSETS": 10,
                    "FUND_CLASSIFICATION": kind, "MANAGING_CORPORATION": "א "}
        out = build.build_flows([row(202610, 1), row(202611, 2), row(202611, None), row(202611, 9, "אחר")])
        self.assertEqual(out["products"]["קרנות השתלמות"]["א"], {"flow": [1.0, 2.0], "assets": 20.0})

    def test_check_rejects_shrink_regression_and_empty(self):
        build.check(snapshot(10), snapshot(10))
        for bad in (snapshot(5), snapshot(10, 202610), snapshot(0)):
            with self.assertRaises(RuntimeError):
                build.check(bad, snapshot(10))


if __name__ == "__main__":
    unittest.main()
