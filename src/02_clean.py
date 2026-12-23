"""Giai đoạn 2: lọc ngoại lai, đánh dấu ngày xấu, điền thiếu.

Lựa chọn (Phụ lục D, đã sửa theo người duyệt ngày 22/12/2026):
    D1  Mặc định (--method threshold): ngoại lai khi x > 200 µg/m³. Tái lập đúng max theo năm của Bảng 2 bài báo.
        Tùy chọn (--method hampel, chỉ để phân tích độ nhạy): Hampel 25 giờ (giữa, min_periods=12),
        MAD trượt × 1,4826 chặn dưới 1,0, ngoại lai khi |x − trung vị| > 5 × MAD, cộng quy tắc đỉnh đơn D1b
        (x > 150 và x > 2,5 × max(giờ trước, giờ sau), bỏ qua NaN).
    D2  Điền thiếu: interpolate(method="time", limit_direction="both")
    D3  Ngày xấu (> 10 giờ NaN sau lọc): giữ trong chuỗi, đánh dấu cột bad_day

Đầu vào : data/processed/pm25_hourly_raw.csv
Đầu ra  : data/processed/pm25_hourly_clean.csv (pm25_raw, pm25_clean, pm25, bad_day)
          results/tables/stage2_outliers.csv, results/tables/stage2_bad_days.csv
          results/figures/fig_outliers_2019-11.png

Chạy: python src/02_clean.py [--method threshold|hampel] [--out <tên file csv>]
"""
import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
PROC_DIR = ROOT / "data" / "processed"
TAB_DIR = ROOT / "results" / "tables"
FIG_DIR = ROOT / "results" / "figures"

HAMPEL_WINDOW, HAMPEL_MIN_PERIODS, HAMPEL_K = 25, 12, 5.0
MAD_SCALE, MAD_FLOOR = 1.4826, 1.0
SPIKE_ABS, SPIKE_RATIO = 150.0, 2.5
ABS_THRESHOLD = 200.0
BAD_DAY_MAX_MISSING = 10
PAPER_MAX = {2018: 168, 2019: 196, 2020: 132, 2021: 167, 2022: 147}


def hampel_mask(s: pd.Series) -> pd.Series:
    """True ở các giờ bị Hampel đánh dấu là ngoại lai.

    MAD trượt = trung vị trượt (cùng cửa sổ) của độ lệch |x − trung vị trượt|.
    Cách này cho đúng 337 giờ như lần chạy thử trong hướng dẫn (xem DECISIONS.md).
    """
    def roll(x: pd.Series):
        return x.rolling(HAMPEL_WINDOW, center=True, min_periods=HAMPEL_MIN_PERIODS)

    med = roll(s).median()
    dev = (s - med).abs()
    mad = (roll(dev).median() * MAD_SCALE).clip(lower=MAD_FLOOR)
    return (dev > HAMPEL_K * mad).fillna(False)


def spike_mask(s: pd.Series) -> pd.Series:
    """True ở đỉnh đơn: x > 150 và x > 2,5 × giá trị lớn hơn của hai giờ liền kề (bỏ qua NaN)."""
    neighbor_max = pd.concat([s.shift(1), s.shift(-1)], axis=1).max(axis=1, skipna=True)
    return ((s > SPIKE_ABS) & (s > SPIKE_RATIO * neighbor_max)).fillna(False)


def yearly_max(s: pd.Series) -> pd.Series:
    return s.groupby(s.index.year).max()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", choices=["threshold", "hampel"], default="threshold",
                    help="threshold: x > 200 (mặc định); hampel: Hampel 5×MAD + D1b (độ nhạy)")
    ap.add_argument("--out", default="pm25_hourly_clean.csv", help="tên file đầu ra trong data/processed/")
    args = ap.parse_args()
    print(f"Phương pháp lọc ngoại lai: {args.method}")

    raw = pd.read_csv(PROC_DIR / "pm25_hourly_raw.csv", index_col="timestamp",
                      parse_dates=True)["pm25_raw"].asfreq("h")

    # --- 2a. Lọc ngoại lai (D1) ---
    if args.method == "threshold":
        m_outlier = (raw > ABS_THRESHOLD).fillna(False)
        rule = np.full(int(m_outlier.sum()), f"gt_{ABS_THRESHOLD:.0f}")
        print(f"Ngưỡng tuyệt đối > {ABS_THRESHOLD:.0f} µg/m³ loại: {int(m_outlier.sum())} giờ")
    else:
        m_hampel = hampel_mask(raw)
        after_hampel = raw.mask(m_hampel)
        print(f"Hampel loại: {int(m_hampel.sum())} giờ   (đối chiếu lần chạy thử: 337)")
        m_spike = spike_mask(after_hampel)
        print(f"Quy tắc đỉnh đơn (D1b) bắt thêm: {int(m_spike.sum())} giờ")
        m_outlier = m_hampel | m_spike
        rule = np.where(m_hampel[m_outlier], "hampel", "spike_D1b")
    print("Số giờ bị loại theo năm:", m_outlier.groupby(raw.index.year).sum().to_dict())
    for t, v in raw[m_outlier].items() if m_outlier.sum() < 20 else []:
        print(f"  {t}  = {v:.0f} µg/m³  (giờ trước {raw.get(t - pd.Timedelta(hours=1))}, "
              f"giờ sau {raw.get(t + pd.Timedelta(hours=1))})")

    clean = raw.mask(m_outlier).rename("pm25_clean")
    outliers = pd.DataFrame({"pm25_raw": raw[m_outlier], "rule": rule})
    TAB_DIR.mkdir(parents=True, exist_ok=True)
    suffix = "" if args.method == "threshold" else "_hampel"
    outliers.to_csv(TAB_DIR / f"stage2_outliers{suffix}.csv", index_label="timestamp")

    # --- Max theo năm ---
    cmp_max = pd.DataFrame({
        "max_goc": yearly_max(raw),
        "max_sau_loc": yearly_max(clean),
        "max_bai_bao": pd.Series(PAPER_MAX),
    })
    print("\nMax theo năm (µg/m³):")
    print(cmp_max.to_string())

    # --- 2b. Ngày xấu ---
    n_missing_day = clean.isna().groupby(clean.index.normalize()).sum()
    bad_days = n_missing_day[n_missing_day > BAD_DAY_MAX_MISSING]
    print(f"\nSố ngày xấu (> {BAD_DAY_MAX_MISSING} giờ thiếu): {len(bad_days)}   (đối chiếu: 115)")
    print("Theo năm:", bad_days.groupby(bad_days.index.year).size().to_dict(),
          "  (đối chiếu: 2018: 7; 2019: 20; 2020: 2; 2021: 18; 2022: 68)")
    bad_days.rename("so_gio_thieu").to_csv(TAB_DIR / f"stage2_bad_days{suffix}.csv", index_label="ngay")
    bad_day_col = pd.Series(clean.index.normalize().isin(bad_days.index), index=clean.index, name="bad_day")
    print(f"Số giờ thuộc ngày xấu: {int(bad_day_col.sum())}")

    # --- 2c. Điền thiếu (D2) ---
    filled = clean.interpolate(method="time", limit_direction="both").rename("pm25")
    print(f"\nSố giờ NaN trước điền: {int(clean.isna().sum())}, sau điền: {int(filled.isna().sum())}")

    out = pd.concat([raw, clean, filled, bad_day_col], axis=1)
    out.to_csv(PROC_DIR / args.out, index_label="timestamp")
    print(f"Đã lưu {PROC_DIR / args.out}: {out.shape}")
    if args.method != "threshold":
        return  # hình chỉ vẽ cho phương án mặc định

    # --- Hình: tuần có đỉnh 08/11/2019 ---
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    win = slice("2019-11-04", "2019-11-11 23:00")
    fig, ax = plt.subplots(figsize=(12, 4.5))
    ax.plot(raw[win].index, raw[win], color="0.6", lw=1, label="Chuỗi gốc")
    ax.plot(filled[win].index, filled[win], color="tab:blue", lw=1.2, label="Sau lọc và điền thiếu")
    r, mo = raw[win], m_outlier[win]
    ax.scatter(r[mo].index, r[mo], color="tab:red", marker="x", zorder=3, s=50,
               label=f"Ngoại lai bị loại (> {ABS_THRESHOLD:.0f} µg/m³)")
    ax.axhline(ABS_THRESHOLD, color="tab:red", ls="--", lw=0.8)
    ax.set_title("PM2.5 theo giờ, 04–11/11/2019: chuỗi gốc và chuỗi đã lọc ngoại lai")
    ax.set_xlabel("Thời gian")
    ax.set_ylabel("PM2.5 (µg/m³)")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig_outliers_2019-11.png", dpi=150)
    print(f"Đã lưu hình {FIG_DIR / 'fig_outliers_2019-11.png'}")


if __name__ == "__main__":
    main()
