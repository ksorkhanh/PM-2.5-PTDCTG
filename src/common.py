"""Hàm dùng chung cho các giai đoạn 5–10: seed, chỉ số đánh giá, đọc dữ liệu, lưu dự báo."""
import os
import random
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC_DIR = ROOT / "data" / "processed"
TAB_DIR = ROOT / "results" / "tables"
FIG_DIR = ROOT / "results" / "figures"
PRED_DIR = ROOT / "results" / "predictions"
MODEL_DIR = ROOT / "models"

SEED = 42
EXPERIMENTS = {
    "tn1": {"train_end": "2020-12-31 23:00", "test_year": "2021"},
    "tn2": {"train_end": "2021-12-31 23:00", "test_year": "2022"},
}

# Phụ lục B – Bảng 3 của bài: R² / MAE / MSE / RMSE / MAPE(%)
PAPER_METRICS = {
    ("ARIMA", "tn1"): (0.64, 6.00, 77.7, 8.82, 41), ("ARIMA", "tn2"): (0.58, 5.55, 73.1, 8.55, 30),
    ("LR", "tn1"): (0.70, 5.65, 66.4, 8.15, 40), ("LR", "tn2"): (0.61, 5.47, 68.8, 8.29, 30),
    ("RF", "tn1"): (0.69, 5.64, 66.7, 8.17, 40), ("RF", "tn2"): (0.62, 5.44, 67.2, 8.20, 30),
    ("LSTM", "tn1"): (0.70, 5.51, 65.8, 8.11, 37), ("LSTM", "tn2"): (0.62, 5.36, 68.4, 8.27, 29),
    ("Bi-LSTM", "tn1"): (0.70, 5.51, 65.6, 8.09, 37), ("Bi-LSTM", "tn2"): (0.62, 5.38, 68.6, 8.28, 29),
    ("CNN+Bi-LSTM", "tn1"): (0.70, 5.52, 65.4, 8.08, 37), ("CNN+Bi-LSTM", "tn2"): (0.62, 5.37, 67.5, 8.21, 29),
}
METRIC_NAMES = ["R2", "MAE", "MSE", "RMSE", "MAPE"]


def set_seed(seed: int = SEED) -> None:
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)
    np.random.seed(seed)
    try:
        import tensorflow as tf
        tf.random.set_seed(seed)
    except ImportError:
        pass


def metrics(y_true, y_pred) -> dict:
    """5 chỉ số trên µg/m³ (Giai đoạn 8, mục 1). MAPE tính theo %."""
    y, p = np.asarray(y_true, float), np.asarray(y_pred, float)
    err = y - p
    mse = np.mean(err ** 2)
    return {
        "R2": 1 - np.sum(err ** 2) / np.sum((y - y.mean()) ** 2),
        "MAE": np.mean(np.abs(err)),
        "MSE": mse,
        "RMSE": np.sqrt(mse),
        "MAPE": np.mean(np.abs(err) / y) * 100,
    }


def format_metrics(m: dict) -> str:
    return (f"R² {m['R2']:.3f} | MAE {m['MAE']:.2f} | MSE {m['MSE']:.1f} | "
            f"RMSE {m['RMSE']:.2f} | MAPE {m['MAPE']:.1f}%")


def format_paper(model: str, exp: str) -> str:
    r2, mae, mse, rmse, mape = PAPER_METRICS[(model, exp)]
    return f"R² {r2:.2f}  | MAE {mae:.2f} | MSE {mse:.1f} | RMSE {rmse:.2f} | MAPE {mape}%"


def load_clean() -> pd.DataFrame:
    df = pd.read_csv(PROC_DIR / "pm25_hourly_clean.csv", index_col="timestamp", parse_dates=True).asfreq("h")
    df["bad_day"] = df["bad_day"].astype(bool)
    return df


def load_supervised(exp: str) -> dict:
    return dict(np.load(PROC_DIR / f"supervised_{exp}.npz"))


def inverse_scale(a, data: dict) -> np.ndarray:
    lo, hi = float(data["scaler_min"]), float(data["scaler_max"])
    return np.asarray(a, float) * (hi - lo) + lo


def save_predictions(model: str, exp: str, t, y_true, y_pred) -> Path:
    PRED_DIR.mkdir(parents=True, exist_ok=True)
    path = PRED_DIR / f"pred_{model.replace('+', '_').lower()}_{exp}.csv"
    pd.DataFrame({"timestamp": pd.to_datetime(t), "y_true": y_true, "y_pred": y_pred}).to_csv(path, index=False)
    return path
