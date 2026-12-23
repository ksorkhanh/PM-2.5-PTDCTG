"""Giai đoạn 6: Hồi quy tuyến tính (LR) và Rừng ngẫu nhiên (RF) trên 24 lag đã chuẩn hóa.

- LR: LinearRegression(fit_intercept=True)
- RF: RandomForestRegressor(n_estimators=100, max_depth=9, max_features=1.0, n_jobs=-1, random_state=SEED)
- D6: không Grid Search, dùng đúng Bảng 1.
- Huấn luyện trên X_train + X_val (toàn bộ giai đoạn huấn luyện; validation chỉ dùng cho mô hình học sâu).
- Dự đoán trên dữ liệu chuẩn hóa, đảo chuẩn hóa rồi mới tính chỉ số.

Đầu ra: models/lr_<tn>.joblib, models/rf_<tn>.joblib, results/predictions/pred_lr|rf_<tn>.csv,
        results/tables/metrics_lr_rf.csv
Chạy: python src/06_lr_rf.py
"""
import sys
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression

from common import (EXPERIMENTS, MODEL_DIR, SEED, TAB_DIR, format_metrics, format_paper, inverse_scale,
                    load_supervised, metrics, save_predictions, set_seed)

sys.stdout.reconfigure(encoding="utf-8")


def build_models() -> dict:
    return {
        "LR": LinearRegression(fit_intercept=True),
        "RF": RandomForestRegressor(n_estimators=100, max_depth=9, max_features=1.0,
                                    n_jobs=-1, random_state=SEED),
    }


def main() -> None:
    set_seed(SEED)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for exp in EXPERIMENTS:
        d = load_supervised(exp)
        X = np.concatenate([d["X_train"], d["X_val"]])
        y = np.concatenate([d["y_train"], d["y_val"]])
        y_true = inverse_scale(d["y_test"], d)
        print(f"\n=== {exp.upper()}: huấn luyện {X.shape}, kiểm tra {d['X_test'].shape} ===")
        for name, model in build_models().items():
            t0 = time.time()
            model.fit(X, y)
            t_fit = time.time() - t0
            y_pred = inverse_scale(model.predict(d["X_test"]), d)
            m = metrics(y_true, y_pred)
            print(f"{name}: thời gian huấn luyện {t_fit:.1f} s")
            if name == "LR":
                coef = model.coef_
                print(f"  Số hệ số LR: {coef.size} (cần 24); intercept {model.intercept_:.4f}; "
                      f"3 hệ số lớn nhất (lag t−k): "
                      f"{ {f't-{24 - i}': round(float(coef[i]), 3) for i in np.argsort(-np.abs(coef))[:3]} }")
                assert coef.size == 24
            print(f"  Tính được: {format_metrics(m)}")
            print(f"  Bài báo  : {format_paper(name, exp)}")
            joblib.dump(model, MODEL_DIR / f"{name.lower()}_{exp}.joblib")
            save_predictions(name, exp, d["t_test"], y_true, y_pred)
            rows.append({"model": name, "exp": exp, "time_fit_s": round(t_fit, 2), "n_train": len(y),
                         "n_eval": len(y_true), **{k: round(v, 4) for k, v in m.items()}})
    out = pd.DataFrame(rows)
    TAB_DIR.mkdir(parents=True, exist_ok=True)
    out.to_csv(TAB_DIR / "metrics_lr_rf.csv", index=False)
    print("\n" + out.to_string(index=False))


if __name__ == "__main__":
    main()
