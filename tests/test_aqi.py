"""Test đơn vị cho src/aqi.py (giá trị tính tay). Chạy: python -m unittest discover -s tests -v"""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from aqi import aqi_level, daily_mean_qd1459, nowcast_pm25, nowcast_window, vn_aqi_pm25  # noqa: E402


class TestVnAqi(unittest.TestCase):
    def test_breakpoints(self):
        # Đúng ngưỡng Bảng 2
        np.testing.assert_array_equal(vn_aqi_pm25([0, 25, 50, 80, 150, 250]), [0, 50, 100, 150, 200, 300])

    def test_interpolation_hand(self):
        # 37,5: (100−50)/(50−25)·(37,5−25)+50 = 75
        # 65  : (150−100)/(80−50)·(65−50)+100 = 125
        # 100 : (200−150)/(150−80)·(100−80)+150 = 164,29 → 164
        # 12,3: 50/25·12,3 = 24,6 → 25 (làm tròn lên ở ,5 trở lên)
        np.testing.assert_array_equal(vn_aqi_pm25([37.5, 65, 100, 12.3]), [75, 125, 164, 25])

    def test_levels(self):
        np.testing.assert_array_equal(aqi_level([0, 50, 51, 100, 101, 150, 151, 200, 201, 300, 301]),
                                      [0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5])

    def test_nowcast_example_qd1459(self):
        # Ví dụ mục 2.3.a của QĐ 1459: các giờ 09:00..20:00, c1 = 20:00. Kết quả trong văn bản: 20,3 µg/m³ (w = 0,61)
        hours_9_to_20 = [26.9, 24.7, 20.5, 23.5, 19.5, 16.5, 19.0, 16.5, 20.3, 22.4, 19.6, 20.6]
        c = hours_9_to_20[::-1]
        self.assertAlmostEqual(nowcast_window(c), 20.3, delta=0.05)

    def test_nowcast_low_weight(self):
        # c1 = 40, c2 = 20, c3..c12 = 10 → w* = 0,25 ≤ 0,5 → w = 0,5
        # tử = 40 + 0,5·20 + 10·(0,5² + … + 0,5¹¹) = 50 + 10·(0,5 − 0,5¹¹) = 54,99512
        # mẫu = 1 + 0,5 + … + 0,5¹¹ = 2 − 0,5¹¹ = 1,999512 → 27,5043
        c = [40, 20] + [10] * 10
        self.assertAlmostEqual(nowcast_window(c), 54.99512 / 1.999512, places=3)

    def test_nowcast_missing(self):
        c = [np.nan, np.nan] + [20] * 10          # thiếu c1, c2 → không tính
        self.assertTrue(np.isnan(nowcast_window(c)))
        c = [np.nan, 30, 30] + [30] * 9           # chỉ thiếu c1 → vẫn tính, trọng số c1 = 0
        self.assertAlmostEqual(nowcast_window(c), 30.0)

    def test_nowcast_series_alignment(self):
        idx = pd.date_range("2021-01-01", periods=13, freq="h")
        s = pd.Series(np.arange(1, 14, dtype=float), index=idx)
        nc = nowcast_pm25(s)
        # giờ cuối (13): c1 = 13, c2 = 12, …, c12 = 2
        self.assertAlmostEqual(nc.iloc[-1], nowcast_window(np.arange(13, 1, -1, dtype=float)))

    def test_daily_window(self):
        # Ngày D = 01:00 D .. 00:00 D+1
        idx = pd.date_range("2021-01-01 00:00", "2021-01-03 00:00", freq="h")
        s = pd.Series(1.0, index=idx)
        s.loc["2021-01-02 00:00"] = 25.0          # thuộc ngày 01/01 theo QĐ
        d = daily_mean_qd1459(s)
        self.assertAlmostEqual(d.loc["2021-01-01"], (23 * 1 + 25) / 24)
        self.assertAlmostEqual(d.loc["2021-01-02"], 1.0)


if __name__ == "__main__":
    unittest.main()
