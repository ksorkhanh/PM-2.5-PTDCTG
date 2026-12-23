"""Giai đoạn 10, mục 1: độ dao động theo seed của CNN+Bi-LSTM ở TN1 và so với chênh lệch giữa các mô hình.

Đầu vào: results/tables/metrics_deep.csv (seed 42), metrics_deep_seed7.csv, metrics_deep_seed123.csv,
         results/tables/metrics_table.csv (Giai đoạn 8)
Đầu ra : results/tables/seed_stability.csv
Chạy   : python src/10_stability.py
"""
import sys

import pandas as pd

from common import TAB_DIR

sys.stdout.reconfigure(encoding="utf-8")

FILES = {42: "metrics_deep.csv", 7: "metrics_deep_seed7.csv", 123: "metrics_deep_seed123.csv"}


def main() -> None:
    rows = []
    for seed, f in FILES.items():
        m = pd.read_csv(TAB_DIR / f)
        r = m[(m["model"] == "CNN+Bi-LSTM") & (m["exp"] == "tn1")].iloc[0]
        rows.append({"seed": seed, "epochs_run": int(r["epochs_run"]), "best_epoch": int(r["best_epoch"]),
                     **{k: r[k] for k in ("R2", "MAE", "MSE", "RMSE", "MAPE")}})
    seeds = pd.DataFrame(rows)
    seeds.to_csv(TAB_DIR / "seed_stability.csv", index=False)
    print("CNN+Bi-LSTM, TN1, 3 seed:")
    print(seeds.round(4).to_string(index=False))
    for k in ("R2", "RMSE", "MAE"):
        s = seeds[k]
        print(f"{k}: TB {s.mean():.4f}, độ lệch chuẩn {s.std(ddof=1):.4f}, khoảng (max − min) {s.max() - s.min():.4f}")

    t = pd.read_csv(TAB_DIR / "metrics_table.csv")
    for exp in ("tn1", "tn2"):
        sub = t[(t["exp"] == exp) & (t["model"] != "Giờ trước (mốc)")].set_index("model")
        no_arima = sub.drop("ARIMA")
        print(f"\n{exp.upper()} – chênh lệch giữa các mô hình (seed 42):")
        print(f"  RMSE: tốt nhất {sub['RMSE'].idxmin()} {sub['RMSE'].min():.3f}, kém nhất {sub['RMSE'].idxmax()} "
              f"{sub['RMSE'].max():.3f} → khoảng {sub['RMSE'].max() - sub['RMSE'].min():.3f}; "
              f"bỏ ARIMA: {no_arima['RMSE'].max() - no_arima['RMSE'].min():.3f}")
        print(f"  R²  : khoảng {sub['R2'].max() - sub['R2'].min():.4f}; bỏ ARIMA: {no_arima['R2'].max() - no_arima['R2'].min():.4f}")
    rng = seeds["RMSE"].max() - seeds["RMSE"].min()
    sub1 = t[(t["exp"] == "tn1") & ~t["model"].isin(["Giờ trước (mốc)", "ARIMA"])]
    print(f"\nTN1: khoảng RMSE theo seed của CNN+Bi-LSTM = {rng:.3f}; khoảng RMSE giữa LR, RF, LSTM, Bi-LSTM, "
          f"CNN+Bi-LSTM = {sub1['RMSE'].max() - sub1['RMSE'].min():.3f}")
    lr = sub1.set_index("model").loc["LR"]
    print(f"Số seed (trong 3) mà CNN+Bi-LSTM có RMSE thấp hơn LR ({lr['RMSE']:.3f}): {(seeds['RMSE'] < lr['RMSE']).sum()}")


if __name__ == "__main__":
    main()
