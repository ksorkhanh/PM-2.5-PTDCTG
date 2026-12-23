"""VN_AQI cho PM2.5 theo Quyết định 1459/QĐ-TCMT ngày 12/11/2019 (đã đối chiếu văn bản gốc, xem DECISIONS.md).

- Bảng 2 (PM2.5, µg/m³): BP = 0, 25, 50, 80, 150, 250, 350, 500 ↔ I = 0, 50, 100, 150, 200, 300, 400, 500.
  AQI giờ dùng Nowcast (công thức 2), AQI ngày dùng trung bình 24 giờ (công thức 1), cùng Bảng 2.
- Nowcast: c1 là giờ hiện tại, c12 cách 12 giờ; w* = Cmin/Cmax; w = w* nếu w* > 1/2, ngược lại w = 1/2;
  Nowcast = Σ w^(i−1)·c_i / Σ w^(i−1); giờ thiếu có trọng số 0; chỉ tính khi ít nhất 2 trong 3 giá trị c1, c2, c3 có dữ liệu.
- AQI làm tròn thành số nguyên.
- Ngày trong QĐ: trung bình 24 giờ từ 01:00 đến 00:00 hôm sau.
"""
import numpy as np
import pandas as pd

BP_PM25 = np.array([0, 25, 50, 80, 150, 250, 350, 500], dtype=float)
I_AQI = np.array([0, 50, 100, 150, 200, 300, 400, 500], dtype=float)

LEVELS = ["Tốt", "Trung bình", "Kém", "Xấu", "Rất xấu", "Nguy hại"]
LEVEL_UPPER = [50, 100, 150, 200, 300, np.inf]  # Tốt 0–50, TB 51–100, Kém 101–150, Xấu 151–200, Rất xấu 201–300, Nguy hại > 300


def round_half_up(x):
    return np.floor(np.asarray(x, float) + 0.5)


def vn_aqi_pm25(conc):
    """AQI (số nguyên) từ nồng độ PM2.5 (Nowcast cho AQI giờ, TB 24 giờ cho AQI ngày). NaN giữ NaN."""
    c = np.asarray(conc, float)
    aqi = np.interp(np.clip(c, 0, BP_PM25[-1]), BP_PM25, I_AQI)  # nội suy tuyến tính từng đoạn = công thức 1/2
    aqi = round_half_up(aqi)
    return np.where(np.isnan(c), np.nan, aqi)


def aqi_level(aqi):
    """Chỉ số mức 0..5 (theo LEVELS); NaN → -1."""
    a = np.asarray(aqi, float)
    idx = np.searchsorted(LEVEL_UPPER, a, side="left")
    return np.where(np.isnan(a), -1, idx)


def nowcast_window(c) -> float:
    """Nowcast từ 12 giá trị [c1, c2, ..., c12] (c1 = giờ hiện tại); NaN là thiếu."""
    c = np.asarray(c, float)
    assert c.size == 12
    if np.sum(~np.isnan(c[:3])) < 2:
        return np.nan
    valid = ~np.isnan(c)
    cmin, cmax = np.min(c[valid]), np.max(c[valid])
    w_star = cmin / cmax if cmax > 0 else 1.0
    w = w_star if w_star > 0.5 else 0.5
    weights = np.where(valid, w ** np.arange(12), 0.0)
    return float(np.sum(weights * np.nan_to_num(c)) / np.sum(weights))


def nowcast_pm25(series: pd.Series) -> pd.Series:
    """Nowcast cho mọi giờ của chuỗi theo giờ (đã asfreq('h')); NaN là thiếu."""
    s = series.asfreq("h")
    # cột i = giá trị cách i giờ (i = 0 là giờ hiện tại = c1)
    lagged = np.stack([s.shift(i).to_numpy() for i in range(12)], axis=1)
    out = np.array([nowcast_window(row) for row in lagged])
    return pd.Series(out, index=s.index, name="nowcast")


def daily_mean_qd1459(series: pd.Series, min_hours: int = 24) -> pd.Series:
    """Trung bình 24 giờ theo QĐ 1459: ngày D = các giờ từ D 01:00 đến D+1 00:00.
    Trả NaN nếu số giờ có dữ liệu < min_hours."""
    s = series.asfreq("h")
    day = (s.index - pd.Timedelta(hours=1)).normalize()
    g = s.groupby(day)
    mean, count = g.mean(), g.count()
    return mean.where(count >= min_hours)
