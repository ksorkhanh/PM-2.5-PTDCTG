"""Giai đoạn 9: VN_AQI giờ và ngày từ nồng độ thực đo và dự báo CNN+Bi-LSTM (Hình 7, 10, 11).

AQI giờ:
    - Thực đo: Nowcast trên chuỗi đã lọc ngoại lai, CHƯA điền thiếu (pm25_clean; giờ thiếu có trọng số 0).
    - Dự báo : Nowcast trên chuỗi dự báo CNN+Bi-LSTM (12 giờ dự báo gần nhất; giờ không có dự báo = thiếu).
    - Đánh giá các giờ không thuộc ngày xấu mà cả hai AQI đều tính được.
AQI ngày (QĐ 1459): trung bình 24 giờ từ 01:00 đến 00:00 hôm sau, cùng Bảng 2; chỉ tính ngày có đủ 24 giờ
    (thực đo đã điền thiếu và dự báo), ngày không phải ngày xấu.
Hình 7: AQI giờ thực đo, trung bình tháng × giờ 2018–2022, thang màu 30–100.

Đầu ra: results/tables/aqi_level_counts.csv, aqi_hourly_confusion_<tn>.csv, aqi_daily_agreement_<tn>.csv,
        aqi_monthly_levels_<tn>.csv, aqi_hourly_<tn>.csv
        results/figures/fig7_aqi_month_hour.png, fig10_aqi_confusion_<tn>.png, fig11_aqi_monthly_<tn>.png
Chạy: python src/09_aqi.py
"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from aqi import LEVELS, aqi_level, daily_mean_qd1459, nowcast_pm25, vn_aqi_pm25
from common import EXPERIMENTS, FIG_DIR, PRED_DIR, TAB_DIR, load_clean

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 220)

MODEL = "CNN+Bi-LSTM"
MIN_RELIABLE = 50
MONTH_LABELS = ["Th1", "Th2", "Th3", "Th4", "Th5", "Th6", "Th7", "Th8", "Th9", "Th10", "Th11", "Th12"]
LEVEL_COLORS = ["#00e400", "#ffff00", "#ff7e00", "#ff0000", "#8f3f97", "#7e0023"]  # Bảng 1 QĐ 1459


def confusion(obs_lvl: np.ndarray, pred_lvl: np.ndarray, n_levels: int = 6) -> pd.DataFrame:
    cm = pd.crosstab(pd.Categorical(obs_lvl, categories=range(n_levels)),
                     pd.Categorical(pred_lvl, categories=range(n_levels)), dropna=False)
    cm.index = [f"Thực đo: {LEVELS[i]}" for i in range(n_levels)]
    cm.columns = [f"Dự báo: {LEVELS[i]}" for i in range(n_levels)]
    return cm


def plot_confusion(cm: pd.DataFrame, title: str, path) -> None:
    keep = [i for i in range(len(LEVELS)) if cm.iloc[i].sum() > 0 or cm.iloc[:, i].sum() > 0]
    sub = cm.iloc[keep, keep]
    pct = sub.div(sub.sum(axis=1).replace(0, np.nan), axis=0) * 100
    fig, ax = plt.subplots(figsize=(1.6 * len(keep) + 2.5, 1.3 * len(keep) + 1.8))
    im = ax.imshow(pct.fillna(0).values, cmap="Blues", vmin=0, vmax=100)
    for r in range(len(keep)):
        for c in range(len(keep)):
            v, n = pct.iat[r, c], sub.iat[r, c]
            txt = f"{v:.1f}%\n({n} giờ)" if not np.isnan(v) else f"–\n({n})"
            ax.text(c, r, txt, ha="center", va="center", fontsize=9,
                    color="white" if (not np.isnan(v) and v > 60) else "black")
    names = [LEVELS[i] for i in keep]
    ax.set_xticks(range(len(keep)), names)
    ax.set_yticks(range(len(keep)), names)
    ax.set_xlabel("Dự báo")
    ax.set_ylabel("Thực đo")
    ax.set_title(title)
    fig.colorbar(im, ax=ax, label="% số giờ của mức thực đo (chuẩn hóa theo hàng)")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> None:
    df = load_clean()
    clean = df["pm25_clean"]

    # --- AQI giờ thực đo cho toàn chuỗi 2018–2022 ---
    nc_obs = nowcast_pm25(clean)
    aqi_obs_all = pd.Series(vn_aqi_pm25(nc_obs), index=nc_obs.index)
    print(f"AQI giờ thực đo 2018–2022: tính được {int(aqi_obs_all.notna().sum()):,} / {len(aqi_obs_all):,} giờ")

    # --- Hình 7 ---
    mh = aqi_obs_all.groupby([aqi_obs_all.index.month, aqi_obs_all.index.hour]).mean().unstack()
    mh.round(1).to_csv(TAB_DIR / "aqi_month_hour_mean.csv")
    jan = mh.loc[1]
    print(f"\nHình 7 – tháng 1: AQI giờ cao nhất lúc {jan.idxmax()}h ({jan.max():.1f}); 3 giờ cao nhất "
          f"{jan.nlargest(3).round(1).to_dict()}; giờ 16–23h TB {jan.loc[16:23].mean():.1f}, 7–11h TB {jan.loc[7:11].mean():.1f}")
    conc_jan = clean.groupby([clean.index.month, clean.index.hour]).mean().unstack().loc[1]
    print(f"So với nồng độ tháng 1 (Hình 6a): giờ cao nhất {conc_jan.idxmax()}h ({conc_jan.max():.1f} µg/m³)")
    lag = (jan.idxmax() - conc_jan.idxmax()) % 24
    print(f"Đỉnh AQI (Nowcast) trễ hơn đỉnh nồng độ {lag} giờ")
    fig, ax = plt.subplots(figsize=(11, 5))
    im = ax.imshow(mh.values, aspect="auto", cmap="YlOrRd", vmin=30, vmax=100)
    ax.set_xticks(range(24), range(24))
    ax.set_yticks(range(12), MONTH_LABELS)
    ax.set_xlabel("Giờ trong ngày")
    ax.set_ylabel("Tháng")
    ax.set_title("Hình 7. VN_AQI giờ (PM2.5, Nowcast) trung bình theo tháng × giờ, 2018–2022")
    fig.colorbar(im, ax=ax, label="VN_AQI")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig7_aqi_month_hour.png", dpi=150)
    plt.close(fig)

    count_rows = []
    for exp, cfg in EXPERIMENTS.items():
        year = cfg["test_year"]
        pred = pd.read_csv(PRED_DIR / f"pred_{MODEL.replace('+', '_').lower()}_{exp}.csv",
                           parse_dates=["timestamp"]).set_index("timestamp")["y_pred"]
        # Chuỗi dự báo đầy đủ giờ (từ 12 giờ trước năm kiểm tra để Nowcast đầu năm có ngữ cảnh: các giờ đó là thiếu)
        full_idx = pd.date_range(pd.Timestamp(f"{year}-01-01") - pd.Timedelta(hours=11), f"{year}-12-31 23:00", freq="h")
        pred_full = pred.reindex(full_idx)
        aqi_pred = pd.Series(vn_aqi_pm25(nowcast_pm25(pred_full)), index=full_idx).loc[year]
        aqi_obs = aqi_obs_all.loc[year]
        good = ~df.loc[year, "bad_day"] & aqi_obs.notna() & aqi_pred.notna()
        print(f"\n=== {exp.upper()} ({year}): giờ đánh giá AQI = {int(good.sum()):,} "
              f"(không ngày xấu: {int((~df.loc[year, 'bad_day']).sum()):,}; bỏ do không tính được Nowcast: "
              f"{int((~df.loc[year, 'bad_day']).sum() - good.sum())})")
        lo, lp = aqi_level(aqi_obs[good]), aqi_level(aqi_pred[good])
        hourly = pd.DataFrame({"aqi_thuc_do": aqi_obs[good], "aqi_du_bao": aqi_pred[good],
                               "muc_thuc_do": [LEVELS[i] for i in lo], "muc_du_bao": [LEVELS[i] for i in lp]})
        hourly.to_csv(TAB_DIR / f"aqi_hourly_{exp}.csv", index_label="timestamp")

        cm = confusion(lo, lp)
        cm.to_csv(TAB_DIR / f"aqi_hourly_confusion_{exp}.csv")
        n_obs = cm.sum(axis=1)
        agree = pd.Series(np.diag(cm.values), index=LEVELS) / n_obs.values * 100
        under = pd.Series([cm.iloc[i, :i].sum() for i in range(6)], index=LEVELS) / n_obs.values * 100
        over = pd.Series([cm.iloc[i, i + 1:].sum() for i in range(6)], index=LEVELS) / n_obs.values * 100
        summary = pd.DataFrame({"so_gio_thuc_do": n_obs.values, "so_gio_du_bao": cm.sum(axis=0).values,
                                "khop_%": agree.round(1), "du_bao_thap_hon_%": under.round(1),
                                "du_bao_cao_hon_%": over.round(1)}, index=LEVELS)
        summary["ghi_chu"] = np.where(summary["so_gio_thuc_do"] == 0, "không có giờ nào",
                                      np.where(summary["so_gio_thuc_do"] < MIN_RELIABLE,
                                               f"< {MIN_RELIABLE} giờ: tỷ lệ khớp không ổn định", ""))
        print("Ma trận nhầm lẫn theo giờ (hàng: thực đo, cột: dự báo; số giờ):")
        print(cm.loc[cm.sum(axis=1) > 0, cm.sum(axis=0) > 0].to_string())
        print("Tỷ lệ theo mức thực đo:")
        print(summary.to_string())
        print(f"Khớp tổng thể: {100 * (lo == lp).mean():.1f}%; dự báo thấp hơn 1 mức trở lên: "
              f"{100 * (lp < lo).mean():.1f}%; cao hơn: {100 * (lp > lo).mean():.1f}%")
        for lvl, row in summary.iterrows():
            count_rows.append({"exp": exp, "muc": lvl, **row.to_dict()})
        plot_confusion(cm, f"Hình 10. Mức VN_AQI giờ: thực đo và dự báo {MODEL} – {exp.upper()} ({year})",
                       FIG_DIR / f"fig10_aqi_confusion_{exp}.png")

        # --- Hình 11: tỷ lệ các mức theo tháng ---
        month = hourly.index.month
        obs_m = pd.crosstab(month, hourly["muc_thuc_do"], normalize="index").reindex(columns=LEVELS, fill_value=0) * 100
        pred_m = pd.crosstab(month, hourly["muc_du_bao"], normalize="index").reindex(columns=LEVELS, fill_value=0) * 100
        monthly = pd.concat({"thuc_do": obs_m, "du_bao": pred_m}, axis=1).round(1)
        monthly.to_csv(TAB_DIR / f"aqi_monthly_levels_{exp}.csv", index_label="thang")
        if exp == "tn2":
            print("Kiểm tra nhận định của bài: TN2 đánh giá quá cao mức 'Kém' vào tháng 1 và 12/2022")
            for m in (1, 12):
                n_m = int((month == m).sum())
                print(f"  Tháng {m}/2022 ({n_m} giờ): 'Kém' thực đo {obs_m.loc[m, 'Kém']:.1f}% "
                      f"({int(((month == m) & (hourly['muc_thuc_do'] == 'Kém')).sum())} giờ), dự báo "
                      f"{pred_m.loc[m, 'Kém']:.1f}% ({int(((month == m) & (hourly['muc_du_bao'] == 'Kém')).sum())} giờ)")
        fig, axes = plt.subplots(1, 2, figsize=(14, 4.8), sharey=True)
        for ax, (name, tab) in zip(axes, (("Thực đo", obs_m), ("Dự báo " + MODEL, pred_m))):
            bottom = np.zeros(len(tab))
            for lvl, col in zip(LEVELS, LEVEL_COLORS):
                if tab[lvl].sum() == 0:
                    continue
                ax.bar(tab.index, tab[lvl], bottom=bottom, color=col, edgecolor="0.4", lw=0.4, label=lvl)
                bottom += tab[lvl].to_numpy()
            ax.set_xticks(range(1, 13), MONTH_LABELS)
            ax.set_title(name)
            ax.set_xlabel("Tháng")
        axes[0].set_ylabel("% số giờ")
        axes[1].legend(title="Mức VN_AQI", bbox_to_anchor=(1.01, 1), loc="upper left")
        fig.suptitle(f"Hình 11. Tỷ lệ các mức VN_AQI giờ theo tháng – {exp.upper()} ({year})")
        fig.tight_layout()
        fig.savefig(FIG_DIR / f"fig11_aqi_monthly_{exp}.png", dpi=150)
        plt.close(fig)

        # --- AQI ngày ---
        obs_d = daily_mean_qd1459(df["pm25"]).loc[year]
        pred_d = daily_mean_qd1459(pred.reindex(pd.date_range(f"{year}-01-01", f"{int(year) + 1}-01-01 00:00", freq="h"))).loc[year]
        bad_days = df["bad_day"].groupby(df.index.normalize()).any().loc[year]
        ok = obs_d.notna() & pred_d.notna() & ~bad_days.reindex(obs_d.index, fill_value=True)
        ld, lpd = aqi_level(vn_aqi_pm25(obs_d[ok])), aqi_level(vn_aqi_pm25(pred_d[ok]))
        cmd = confusion(ld, lpd)
        n_d = cmd.sum(axis=1)
        cmd["so_ngay_thuc_do"] = n_d
        cmd["khop_%"] = (pd.Series(np.diag(cmd.iloc[:, :6].values), index=cmd.index) / n_d.replace(0, np.nan) * 100).round(1)
        cmd.to_csv(TAB_DIR / f"aqi_daily_agreement_{exp}.csv")
        print(f"AQI ngày (01:00–00:00, đủ 24 giờ, không ngày xấu): {int(ok.sum())} ngày; "
              f"bỏ {int((~ok).sum())} ngày; khớp tổng thể {100 * (ld == lpd).mean():.1f}%")
        print(cmd.loc[cmd["so_ngay_thuc_do"] > 0].to_string())

    counts = pd.DataFrame(count_rows)
    counts.to_csv(TAB_DIR / "aqi_level_counts.csv", index=False)
    print("\nĐã lưu bảng và Hình 7, 10, 11.")


if __name__ == "__main__":
    main()
