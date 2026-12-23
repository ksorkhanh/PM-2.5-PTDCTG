"""Giai đoạn 5: ARIMA.

1. pmdarima.auto_arima trên chuỗi huấn luyện (µg/m³, đã điền thiếu):
   start_p=1, max_p=5, start_q=1, max_q=5, d=1, seasonal=False, stepwise=True, information_criterion="aic".
2. D5: ước lượng lại đúng bậc đó bằng statsmodels ARIMA (MLE), rồi .append(chuỗi kiểm tra, refit=False):
   tham số giữ nguyên, trạng thái được cập nhật bằng giá trị thực đo từng giờ; lấy dự báo một bước
   (predict với dynamic=False) cho mọi giờ của năm kiểm tra.
3. Đánh giá trên các giờ không thuộc ngày xấu (đúng tập t_test của Giai đoạn 4).

Đầu ra: results/predictions/pred_arima_<tn>.csv, models/arima_<tn>_summary.txt, results/tables/metrics_arima.csv
Chạy: python src/05_arima.py [--exp tn1 tn2]
"""
import argparse
import sys
import time
import warnings

import numpy as np
import pandas as pd
import pmdarima as pm
from statsmodels.tsa.arima.model import ARIMA

from common import (EXPERIMENTS, MODEL_DIR, SEED, TAB_DIR, format_metrics, format_paper, load_clean,
                    load_supervised, metrics, save_predictions, set_seed)

sys.stdout.reconfigure(encoding="utf-8")
warnings.filterwarnings("ignore")


def run(exp: str, df: pd.DataFrame) -> dict:
    cfg = EXPERIMENTS[exp]
    series = df["pm25"]
    train = series.loc[:cfg["train_end"]]
    test_period = series.loc[cfg["test_year"]]
    print(f"\n=== ARIMA {exp.upper()}: huấn luyện {len(train):,} giờ, kiểm tra {len(test_period):,} giờ ===", flush=True)

    t0 = time.time()
    auto = pm.auto_arima(train.to_numpy(), start_p=1, max_p=5, start_q=1, max_q=5, d=1,
                         seasonal=False, stepwise=True, information_criterion="aic",
                         method="lbfgs", suppress_warnings=True, error_action="ignore", trace=True)
    t_auto = time.time() - t0
    order, with_int = auto.order, auto.with_intercept
    print(f"auto_arima chọn ARIMA{order}, intercept/drift = {with_int}, AIC = {auto.aic():.1f}, "
          f"thời gian {t_auto:.1f} s", flush=True)

    # Với d = 1, hằng số của pmdarima tương ứng xu hướng tuyến tính (drift) "t" trong statsmodels
    t0 = time.time()
    res = ARIMA(train, order=order, trend="t" if with_int else "n").fit()
    res_full = res.append(test_period, refit=False)
    pred = res_full.predict(start=test_period.index[0], end=test_period.index[-1], dynamic=False)
    t_fc = time.time() - t0
    print(f"statsmodels fit + append + dự báo 1 bước: {t_fc:.1f} s; AIC statsmodels = {res.aic:.1f}", flush=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    (MODEL_DIR / f"arima_{exp}_summary.txt").write_text(str(res.summary()), encoding="utf-8")

    # Kiểm tra dự báo một bước có dùng giá trị thực đo của giờ trước (không phải dự báo nhiều bước)
    naive = test_period.shift(1)
    print(f"Tương quan dự báo ARIMA với giá trị giờ trước: {np.corrcoef(pred[1:], naive[1:])[0, 1]:.3f}")

    data = load_supervised(exp)
    t_eval = pd.to_datetime(data["t_test"])
    y_true = series.loc[t_eval].to_numpy()
    y_pred = pred.loc[t_eval].to_numpy()
    m = metrics(y_true, y_pred)
    print(f"Số giờ đánh giá (bỏ ngày xấu): {len(t_eval):,}")
    print(f"Tính được: {format_metrics(m)}")
    print(f"Bài báo  : {format_paper('ARIMA', exp)}")
    save_predictions("ARIMA", exp, t_eval, y_true, y_pred)
    return {"model": "ARIMA", "exp": exp, "order": str(order), "drift": with_int,
            "time_auto_arima_s": round(t_auto, 1), "time_forecast_s": round(t_fc, 1),
            "n_eval": len(t_eval), **{k: round(v, 4) for k, v in m.items()}}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", nargs="+", default=list(EXPERIMENTS))
    args = ap.parse_args()
    set_seed(SEED)
    df = load_clean()
    rows = [run(exp, df) for exp in args.exp]
    TAB_DIR.mkdir(parents=True, exist_ok=True)
    out = pd.DataFrame(rows)
    out.to_csv(TAB_DIR / "metrics_arima.csv", index=False)
    print("\n" + out.to_string(index=False))


if __name__ == "__main__":
    main()
