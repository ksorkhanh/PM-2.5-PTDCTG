"""Giai đoạn 8: đánh giá tổng hợp (Bảng 3, Hình 8–9, giờ ô nhiễm cao, sai số theo tháng 2021).

Đọc dự báo đã lưu ở results/predictions/ (Giai đoạn 5–7), thêm mốc "giờ sau = giờ trước" (D8).
Mọi chỉ số tính trên µg/m³, chỉ các giờ không thuộc ngày xấu (tập t_test của Giai đoạn 4).

Bổ sung: phân tích độ nhạy theo tập giờ đánh giá (dùng LR và mốc giờ trước) để giải thích lệch TN2:
    (a) bỏ ngày xấu (mặc định), (b) mọi giờ có số đo thật (kể cả ngày xấu), (c) mọi giờ của năm (gồm giờ đã nội suy).

Đầu ra: results/tables/metrics_table.csv, metrics_high_pm.csv, metrics_monthly_2021.csv, metrics_eval_set_sensitivity.csv
        results/figures/fig8_scatter.png, fig9_daily_2021.png
Chạy: python src/08_evaluate.py
"""
import sys

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import (EXPERIMENTS, FIG_DIR, METRIC_NAMES, MODEL_DIR, PAPER_METRICS, PRED_DIR, TAB_DIR,
                    load_clean, load_supervised, metrics)

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 220)

MODELS = ["ARIMA", "LR", "RF", "LSTM", "Bi-LSTM", "CNN+Bi-LSTM"]
BASELINE = "Giờ trước (mốc)"
HIGH_PM = 50.0


def load_pred(model: str, exp: str) -> pd.DataFrame:
    path = PRED_DIR / f"pred_{model.replace('+', '_').lower()}_{exp}.csv"
    return pd.read_csv(path, parse_dates=["timestamp"]).set_index("timestamp")


def persistence(series: pd.Series, t: pd.DatetimeIndex) -> pd.DataFrame:
    """ŷ_t = y_{t−1}: giá trị giờ trước trong chuỗi đầu vào (đã điền thiếu), giống phần tử cuối của X."""
    return pd.DataFrame({"y_true": series.loc[t].to_numpy(),
                         "y_pred": series.shift(1).loc[t].to_numpy()}, index=t)


def main() -> None:
    df = load_clean()
    series = df["pm25"]
    preds = {}
    for exp in EXPERIMENTS:
        t_eval = pd.to_datetime(load_supervised(exp)["t_test"])
        for model in MODELS:
            p = load_pred(model, exp)
            assert p.index.equals(t_eval), f"{model} {exp}: tập giờ đánh giá khác t_test"
            assert np.allclose(p["y_true"], series.loc[t_eval], atol=1e-3)
            # Dùng y_true từ chuỗi gốc cho mọi mô hình: y_true đảo chuẩn hóa từ float32 có sai số làm tròn
            # (ví dụ 50 → 50,000004) làm lệch ngưỡng "> 50" giữa các mô hình
            p["y_true"] = series.loc[t_eval].to_numpy()
            preds[(model, exp)] = p
        preds[(BASELINE, exp)] = persistence(series, t_eval)

    # --- 1–3. Bảng 3 ---
    rows = []
    for (model, exp), p in preds.items():
        m = metrics(p["y_true"], p["y_pred"])
        row = {"model": model, "exp": exp, "n_eval": len(p), **{k: round(v, 4) for k, v in m.items()}}
        paper = PAPER_METRICS.get((model, exp))
        for k, v in zip(METRIC_NAMES, paper if paper else [np.nan] * 5):
            row[f"{k}_bai"] = v
        for k in METRIC_NAMES:
            row[f"{k}_lech_%"] = round(100 * (row[k] - row[f"{k}_bai"]) / row[f"{k}_bai"], 1) if paper else np.nan
        rows.append(row)
    table = pd.DataFrame(rows).sort_values(["exp", "model"], key=lambda s: s.map(
        {m: i for i, m in enumerate(MODELS + [BASELINE])}) if s.name == "model" else s)
    TAB_DIR.mkdir(parents=True, exist_ok=True)
    table.to_csv(TAB_DIR / "metrics_table.csv", index=False)

    for exp in EXPERIMENTS:
        sub = table[table["exp"] == exp].set_index("model")
        print(f"\n=== Bảng 3 – {exp.upper()}: tính được (bài báo) ===")
        show = pd.DataFrame({
            "R2": sub.apply(lambda r: f"{r['R2']:.3f} ({r['R2_bai']:.2f})" if r.name != BASELINE else f"{r['R2']:.3f}", axis=1),
            "MAE": sub.apply(lambda r: f"{r['MAE']:.2f} ({r['MAE_bai']:.2f})" if r.name != BASELINE else f"{r['MAE']:.2f}", axis=1),
            "MSE": sub.apply(lambda r: f"{r['MSE']:.1f} ({r['MSE_bai']:.1f})" if r.name != BASELINE else f"{r['MSE']:.1f}", axis=1),
            "RMSE": sub.apply(lambda r: f"{r['RMSE']:.2f} ({r['RMSE_bai']:.2f})" if r.name != BASELINE else f"{r['RMSE']:.2f}", axis=1),
            "MAPE": sub.apply(lambda r: f"{r['MAPE']:.1f}% ({r['MAPE_bai']:.0f}%)" if r.name != BASELINE else f"{r['MAPE']:.1f}%", axis=1),
        })
        print(show.to_string())

        # Thứ hạng
        ours = sub.drop(BASELINE)
        print("Thứ hạng theo RMSE (tính được):", " < ".join(ours["RMSE"].sort_values().index))
        print("Thứ hạng theo RMSE (bài báo)  :", " < ".join(ours["RMSE_bai"].sort_values().index))
        print("Thứ hạng theo MAE  (tính được):", " < ".join(ours["MAE"].sort_values().index))
        print("Thứ hạng theo MAE  (bài báo)  :", " < ".join(ours["MAE_bai"].sort_values().index))

        # So với mốc giờ trước
        b = sub.loc[BASELINE]
        print(f"So với mốc giờ trước (R² {b['R2']:.3f}, MAE {b['MAE']:.2f}, RMSE {b['RMSE']:.2f}):")
        for model, r in ours.iterrows():
            print(f"  {model:<12} ΔR² {r['R2'] - b['R2']:+.3f} | MAE giảm {100 * (1 - r['MAE'] / b['MAE']):.1f}% | "
                  f"RMSE giảm {100 * (1 - r['RMSE'] / b['RMSE']):.1f}%")

        # Lệch bài > 10%
        lech = []
        for model, r in ours.iterrows():
            for k in METRIC_NAMES:
                if abs(r[f"{k}_lech_%"]) > 10:
                    lech.append(f"{model} {k}: {r[k]:.3f} so với {r[f'{k}_bai']} ({r[f'{k}_lech_%']:+.1f}%)")
        print(f"Các chỉ số lệch bài > 10%: {len(lech)}")
        for s in lech:
            print("  " + s)

    # --- 6. Sai số ở giờ ô nhiễm cao ---
    hp_rows = []
    for (model, exp), p in preds.items():
        hp = p[p["y_true"] > HIGH_PM]
        err = hp["y_pred"] - hp["y_true"]
        hp_rows.append({"model": model, "exp": exp, "n_gio": len(hp), "MAE": round(err.abs().mean(), 2),
                        "sai_so_co_dau": round(err.mean(), 2),
                        "ty_le_doan_thap_%": round(100 * (err < 0).mean(), 1)})
    hp_tab = pd.DataFrame(hp_rows)
    hp_tab.to_csv(TAB_DIR / "metrics_high_pm.csv", index=False)
    print(f"\n=== Sai số ở giờ có thực đo > {HIGH_PM:.0f} µg/m³ (sai số có dấu = mean(ŷ − y)) ===")
    print(hp_tab.to_string(index=False))

    # --- 7. Sai số theo tháng của năm 2021 (TN1) ---
    mon_rows = []
    for model in MODELS + [BASELINE]:
        p = preds[(model, "tn1")]
        for month, g in p.groupby(p.index.month):
            ae = (g["y_true"] - g["y_pred"]).abs()
            mon_rows.append({"model": model, "thang": month, "n_gio": len(g), "TB_thuc_do": round(g["y_true"].mean(), 2),
                             "MAE": round(ae.mean(), 2), "MAPE": round(100 * (ae / g["y_true"]).mean(), 1)})
    mon = pd.DataFrame(mon_rows)
    mon.to_csv(TAB_DIR / "metrics_monthly_2021.csv", index=False)
    print("\n=== MAPE (%) theo tháng, năm 2021 (TN1) ===")
    print(mon.pivot(index="model", columns="thang", values="MAPE").loc[MODELS + [BASELINE]].to_string())
    print("MAE theo tháng:")
    print(mon.pivot(index="model", columns="thang", values="MAE").loc[MODELS + [BASELINE]].to_string())
    print("Thực đo TB và số giờ theo tháng:",
          mon[mon["model"] == "LR"].set_index("thang")[["TB_thuc_do", "n_gio"]].T.to_string())
    p = preds[("CNN+Bi-LSTM", "tn1")]
    ape = (p["y_true"] - p["y_pred"]).abs() / p["y_true"]
    jas = p.index.month.isin([7, 8, 9])
    print(f"CNN+Bi-LSTM TN1: MAPE tháng 7–9 = {100 * ape[jas].mean():.1f}%, các tháng khác = {100 * ape[~jas].mean():.1f}%; "
          f"tháng 7–9 chiếm {100 * jas.mean():.1f}% số giờ và {100 * ape[jas].sum() / ape.sum():.1f}% tổng sai số tương đối")

    # --- Độ nhạy theo tập giờ đánh giá ---
    sens_rows = []
    for exp, cfg in EXPERIMENTS.items():
        d = load_supervised(exp)
        lo, hi = float(d["scaler_min"]), float(d["scaler_max"])
        year = df.loc[cfg["test_year"]]
        t_all = year.index
        X = np.stack([((series.shift(k).loc[t_all] - lo) / (hi - lo)).to_numpy() for k in range(24, 0, -1)], axis=1)
        lr = joblib.load(MODEL_DIR / f"lr_{exp}.joblib")
        lr_all = pd.Series(lr.predict(X) * (hi - lo) + lo, index=t_all)
        sets = {
            "a_bo_ngay_xau": ~year["bad_day"],
            "b_moi_gio_co_so_do": year["pm25_clean"].notna(),
            "c_moi_gio_ca_noi_suy": pd.Series(True, index=t_all),
        }
        for set_name, mask in sets.items():
            t = t_all[mask.to_numpy()]
            for model, yp in (("LR", lr_all.loc[t]), (BASELINE, series.shift(1).loc[t])):
                m = metrics(series.loc[t], yp)
                sens_rows.append({"exp": exp, "tap_danh_gia": set_name, "model": model, "n_gio": len(t),
                                  **{k: round(v, 3) for k, v in m.items()}})
    sens = pd.DataFrame(sens_rows)
    sens.to_csv(TAB_DIR / "metrics_eval_set_sensitivity.csv", index=False)
    print("\n=== Độ nhạy theo tập giờ đánh giá (LR và mốc giờ trước) ===")
    print(sens.to_string(index=False))
    print("Bài báo LR: TN1 0,70 / 5,65 / 66,4 / 8,15 / 40% | TN2 0,61 / 5,47 / 68,8 / 8,29 / 30%")

    # --- 4. Hình 8: tán xạ ---
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(2, 6, figsize=(24, 8.5), sharex=True, sharey=True)
    lim = 0, 175
    for i, exp in enumerate(EXPERIMENTS):
        for j, model in enumerate(MODELS):
            ax = axes[i, j]
            p = preds[(model, exp)]
            m = metrics(p["y_true"], p["y_pred"])
            ax.scatter(p["y_true"], p["y_pred"], s=3, alpha=0.25, color="tab:blue", rasterized=True)
            ax.plot(lim, lim, color="tab:red", lw=1, label="Đường 1:1")
            ax.set_xlim(lim)
            ax.set_ylim(lim)
            ax.set_title(f"{model} – {exp.upper()}\nR² = {m['R2']:.3f}, RMSE = {m['RMSE']:.2f}", fontsize=10)
            ax.grid(alpha=0.3)
            if i == 1:
                ax.set_xlabel("Thực đo (µg/m³)")
            if j == 0:
                ax.set_ylabel("Dự báo (µg/m³)")
    axes[0, 0].legend(loc="upper left")
    fig.suptitle("Hình 8. PM2.5 thực đo và dự báo theo giờ (TN1: năm 2021, TN2: năm 2022; bỏ ngày xấu)")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig8_scatter.png", dpi=130)
    plt.close(fig)

    # --- 5. Hình 9: trung bình ngày năm 2021 ---
    fig, axes = plt.subplots(3, 2, figsize=(16, 11), sharex=True, sharey=True)
    for ax, model in zip(axes.ravel(), MODELS):
        p = preds[(model, "tn1")]
        daily = p.resample("D").mean()
        ax.plot(daily.index, daily["y_true"], color="0.3", lw=1.2, label="Thực đo")
        ax.plot(daily.index, daily["y_pred"], color="tab:orange", lw=1.2, label="Dự báo")
        ax.set_title(model)
        ax.set_ylabel("PM2.5 TB ngày (µg/m³)")
        ax.grid(alpha=0.3)
        ax.legend(loc="upper right")
    fig.suptitle("Hình 9. Trung bình ngày của PM2.5 thực đo và dự báo, năm 2021 (TN1; ngày xấu để trống)")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig9_daily_2021.png", dpi=130)
    plt.close(fig)
    print("\nĐã lưu Hình 8, Hình 9.")


if __name__ == "__main__":
    main()
