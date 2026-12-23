"""Giai đoạn 3: mô tả dữ liệu (Bảng 2, Kruskal–Wallis, Hình 5–6, ghi chú COVID-19).

Dùng chuỗi đã lọc ngoại lai, TRƯỚC khi điền thiếu (cột pm25_clean).
Trung bình 24 giờ = trung bình các giờ hợp lệ trong ngày (ngày không có giờ hợp lệ nào bị bỏ).
Hình 7 (VN_AQI tháng × giờ) làm sau Giai đoạn 9.

Đầu vào : data/processed/pm25_hourly_clean.csv
Đầu ra  : results/tables/table2_descriptive.csv, results/tables/stage3_monthly_mean.csv,
          results/tables/stage3_month_hour_mean.csv,
          results/figures/fig5_monthly_mean.png, results/figures/fig6_month_hour.png

Chạy: python src/03_describe.py
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 200)

ROOT = Path(__file__).resolve().parents[1]
PROC_DIR = ROOT / "data" / "processed"
TAB_DIR = ROOT / "results" / "tables"
FIG_DIR = ROOT / "results" / "figures"

STATS = ["mean", "sd", "median", "min", "max"]
# Phụ lục B: Bảng 2 của bài (Mean / SD / Median / Min / Max)
PAPER_DAILY = {
    "2018": [26.31, 12.13, 23.46, 3.40, 68.08], "2019": [25.79, 12.36, 22.73, 3.25, 98.32],
    "2020": [23.17, 9.31, 21.31, 7.46, 63.58], "2021": [22.37, 10.86, 20.04, 6.96, 87.42],
    "2022": [23.80, 11.00, 20.88, 7.29, 125.00], "2018-2022": [24.32, 11.32, 21.75, 3.25, 125.00],
}
PAPER_HOURLY = {
    "2018": [26.31, 17.65, 22.00, 1.00, 168.00], "2019": [25.82, 17.20, 21.00, 1.00, 196.00],
    "2020": [23.17, 13.90, 20.00, 1.00, 132.00], "2021": [22.38, 14.89, 19.00, 1.00, 167.00],
    "2022": [23.64, 13.44, 20.02, 1.00, 147.00], "2018-2022": [24.43, 16.05, 20.00, 1.00, 196.00],
}
MONTH_LABELS = ["Th1", "Th2", "Th3", "Th4", "Th5", "Th6", "Th7", "Th8", "Th9", "Th10", "Th11", "Th12"]


def describe(x: pd.Series) -> list[float]:
    x = x.dropna()
    return [x.mean(), x.std(ddof=1), x.median(), x.min(), x.max()]


def table2(hourly: pd.Series, daily: pd.Series) -> pd.DataFrame:
    rows = []
    periods = [(str(y), str(y)) for y in range(2018, 2023)] + [("2018-2022", slice("2018", "2022"))]
    for label, sel in periods:
        for kind, series, paper in (("24h", daily, PAPER_DAILY), ("gio", hourly, PAPER_HOURLY)):
            ours = describe(series.loc[sel])
            for stat, o, p in zip(STATS, ours, paper[label]):
                rows.append({"giai_doan": label, "loai": kind, "chi_so": stat,
                             "tinh_duoc": round(o, 2), "bai_bao": p,
                             "chenh_lech": round(o - p, 2),
                             "chenh_lech_%": round(100 * (o - p) / p, 1)})
    return pd.DataFrame(rows)


def main() -> None:
    df = pd.read_csv(PROC_DIR / "pm25_hourly_clean.csv", index_col="timestamp", parse_dates=True)
    hourly = df["pm25_clean"]
    daily = hourly.resample("D").mean()  # bỏ qua NaN; ngày không có giờ hợp lệ → NaN
    n_hours_day = hourly.resample("D").count()
    print(f"Số ngày có ít nhất 1 giờ hợp lệ: {int(daily.notna().sum())} / {len(daily)}")
    print(f"Số ngày chỉ có 1–6 giờ hợp lệ: {int(((n_hours_day >= 1) & (n_hours_day <= 6)).sum())}")

    # --- 1. Bảng 2 ---
    t2 = table2(hourly, daily)
    TAB_DIR.mkdir(parents=True, exist_ok=True)
    t2.to_csv(TAB_DIR / "table2_descriptive.csv", index=False)
    for kind, name in (("24h", "Trung bình 24 giờ"), ("gio", "Theo giờ")):
        sub = t2[t2["loai"] == kind]
        print(f"\n=== Bảng 2 – {name}: tính được (bài báo) [chênh lệch] ===")
        wide = sub.assign(o=lambda d: d["tinh_duoc"].map("{:.2f}".format) + " (" + d["bai_bao"].map("{:.2f}".format)
                          + ") [" + d["chenh_lech"].map("{:+.2f}".format) + "]")
        print(wide.pivot(index="giai_doan", columns="chi_so", values="o")[STATS].to_string())
    big = t2[t2["chenh_lech_%"].abs() > 5]
    print(f"\nCác ô lệch bài > 5%: {len(big)}")
    if len(big):
        print(big.to_string(index=False))

    # Ngày có trung bình 24 giờ lớn nhất của 2022 (bài: 125,00)
    d22 = daily.loc["2022"]
    t_max = d22.idxmax()
    print(f"\nNgày có TB 24 giờ lớn nhất 2022: {t_max.date()} = {d22.max():.2f}, "
          f"dựa trên {int(n_hours_day[t_max])} giờ hợp lệ")

    # --- 2. Kruskal–Wallis trên trung bình 24 giờ giữa 5 năm ---
    groups = [daily.loc[str(y)].dropna().values for y in range(2018, 2023)]
    h, p = stats.kruskal(*groups)
    print(f"\nKruskal–Wallis (TB 24 giờ, 5 năm): H = {h:.3f}, p = {p:.3g}  (bài: p > 0,05)")
    print("Trung vị TB 24 giờ theo năm:", {y: round(float(np.median(g)), 2) for y, g in zip(range(2018, 2023), groups)})

    # --- 3. Hình 5: trung bình theo tháng ---
    monthly = hourly.groupby([hourly.index.year, hourly.index.month]).mean().unstack()
    monthly.index.name, monthly.columns.name = "nam", "thang"
    monthly.round(2).to_csv(TAB_DIR / "stage3_monthly_mean.csv")
    print("\nTrung bình theo tháng (µg/m³):")
    print(monthly.round(1).to_string())
    clim = hourly.groupby(hourly.index.month).mean()
    print("Trung bình theo tháng gộp 2018–2022:", clim.round(1).to_dict())
    print(f"Tháng cao nhất: {clim.idxmax()} ({clim.max():.1f}); thấp nhất: {clim.idxmin()} ({clim.min():.1f})")

    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(10, 4.8))
    for year, row in monthly.iterrows():
        ax.plot(range(1, 13), row.values, marker="o", label=str(year))
    ax.axvspan(6.5, 9.5, color="0.9", zorder=0)
    ax.text(8, ax.get_ylim()[1] * 0.97, "Giãn cách 2021\n(tháng 7–9)", ha="center", va="top", fontsize=9)
    ax.set_xticks(range(1, 13), MONTH_LABELS)
    ax.set_xlabel("Tháng")
    ax.set_ylabel("PM2.5 trung bình (µg/m³)")
    ax.set_title("Hình 5. Nồng độ PM2.5 trung bình theo tháng, 2018–2022")
    ax.legend(title="Năm")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig5_monthly_mean.png", dpi=150)
    plt.close(fig)

    # --- 4. Hình 6: tháng × giờ và trung bình theo giờ trong ngày ---
    mh = hourly.groupby([hourly.index.month, hourly.index.hour]).mean().unstack()
    mh.index.name, mh.columns.name = "thang", "gio"
    mh.round(2).to_csv(TAB_DIR / "stage3_month_hour_mean.csv")
    diurnal = hourly.groupby(hourly.index.hour).mean()
    print("\nTrung bình theo giờ trong ngày:", diurnal.round(1).to_dict())
    print(f"Giờ thấp nhất: {diurnal.idxmin()}h ({diurnal.min():.1f}); giờ đỉnh: {diurnal.idxmax()}h ({diurnal.max():.1f})"
          "   (bài: thấp nhất 1–2h, đỉnh 9h)")
    jan = mh.loc[1]
    print(f"Tháng 1: giờ cao nhất {jan.idxmax()}h ({jan.max():.1f}); 3 giờ cao nhất: "
          f"{jan.nlargest(3).round(1).to_dict()}")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5), gridspec_kw={"width_ratios": [1.6, 1]})
    im = ax1.imshow(mh.values, aspect="auto", cmap="YlOrRd", origin="upper")
    ax1.set_xticks(range(24), range(24))
    ax1.set_yticks(range(12), MONTH_LABELS)
    ax1.set_xlabel("Giờ trong ngày")
    ax1.set_ylabel("Tháng")
    ax1.set_title("(a) PM2.5 trung bình theo tháng × giờ")
    fig.colorbar(im, ax=ax1, label="µg/m³")
    ax2.plot(diurnal.index, diurnal.values, marker="o")
    ax2.set_xticks(range(0, 24, 2))
    ax2.set_xlabel("Giờ trong ngày")
    ax2.set_ylabel("PM2.5 trung bình (µg/m³)")
    ax2.set_title("(b) Trung bình theo giờ trong ngày")
    ax2.grid(alpha=0.3)
    fig.suptitle("Hình 6. Biến động PM2.5 theo tháng và giờ, 2018–2022")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig6_month_hour.png", dpi=150)
    plt.close(fig)

    # --- 6. Ghi chú COVID-19: trung bình tháng 7–9 ---
    jas = monthly[[7, 8, 9]].copy()
    jas["TB_7_9"] = hourly[hourly.index.month.isin([7, 8, 9])].groupby(lambda t: t.year).mean()
    print("\nTrung bình tháng 7–9 theo năm (µg/m³):")
    print(jas.round(2).to_string())


if __name__ == "__main__":
    main()
