"""Giai đoạn 4: chuẩn bị dữ liệu học có giám sát (cửa sổ 24 giờ → giờ kế tiếp).

Lựa chọn:
    D4  MinMaxScaler [0, 1], fit CHỈ trên các giờ của giai đoạn huấn luyện của từng thí nghiệm
    D3  Bỏ mẫu có giờ đích t thuộc ngày xấu (cửa sổ đầu vào vẫn được dùng giờ của ngày xấu đã điền)
    Validation: 10% mẫu cuối của tập huấn luyện, giữ thứ tự thời gian

Mẫu: X = pm25[t−24 … t−1], y = pm25[t]. Mẫu thuộc tập kiểm tra khi t nằm trong năm kiểm tra;
cửa sổ đầu tiên của năm kiểm tra dùng các giờ cuối năm trước.
Mẫu huấn luyện bắt đầu từ t = 2018-01-02 00:00 (24 giờ đầu không đủ lịch sử).

Đầu vào : data/processed/pm25_hourly_clean.csv
Đầu ra  : data/processed/supervised_tn1.npz, data/processed/supervised_tn2.npz
          Mỗi file: X_train, y_train, X_val, y_val, X_test, y_test (đã chuẩn hóa, X có dạng (n, 24)),
          t_train, t_val, t_test (thời điểm giờ đích, chuỗi ISO), scaler_min, scaler_max (µg/m³)

Chạy: python src/04_prepare.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
PROC_DIR = ROOT / "data" / "processed"

LOOKBACK = 24
VAL_FRACTION = 0.10
EXPERIMENTS = {
    "tn1": {"train_end": "2020-12-31 23:00", "test_year": "2021"},
    "tn2": {"train_end": "2021-12-31 23:00", "test_year": "2022"},
}


def make_windows(values: np.ndarray, lookback: int) -> tuple[np.ndarray, np.ndarray]:
    """X[i] = values[i : i+lookback], y[i] = values[i+lookback]."""
    X = np.lib.stride_tricks.sliding_window_view(values[:-1], lookback)
    y = values[lookback:]
    return X.copy(), y.copy()


def build(df: pd.DataFrame, name: str, train_end: str, test_year: str) -> None:
    series = df["pm25"]
    test_end = f"{test_year}-12-31 23:00"
    used = series.loc[:test_end]

    scaler = MinMaxScaler(feature_range=(0, 1))
    scaler.fit(series.loc[:train_end].to_numpy().reshape(-1, 1))
    scaled = scaler.transform(used.to_numpy().reshape(-1, 1)).ravel()

    X, y = make_windows(scaled, LOOKBACK)
    t = used.index[LOOKBACK:]
    bad = df["bad_day"].loc[t].to_numpy()

    in_train = t <= pd.Timestamp(train_end)
    in_test = t.year == int(test_year)
    print(f"\n=== {name.upper()}: huấn luyện ≤ {train_end}, kiểm tra năm {test_year} ===")
    print(f"Scaler fit trên {len(series.loc[:train_end]):,} giờ: min = {scaler.data_min_[0]:.2f}, "
          f"max = {scaler.data_max_[0]:.2f} µg/m³")
    print(f"Mẫu trước khi bỏ ngày xấu: huấn luyện {in_train.sum():,}, kiểm tra {in_test.sum():,}")
    print(f"Bỏ do ngày xấu: huấn luyện {(in_train & bad).sum():,}, kiểm tra {(in_test & bad).sum():,}")

    tr_idx = np.where(in_train & ~bad)[0]
    te_idx = np.where(in_test & ~bad)[0]
    n_val = int(round(VAL_FRACTION * len(tr_idx)))
    fit_idx, val_idx = tr_idx[:-n_val], tr_idx[-n_val:]

    sets = {"train": fit_idx, "val": val_idx, "test": te_idx}
    out = {"scaler_min": scaler.data_min_[0], "scaler_max": scaler.data_max_[0]}
    for key, idx in sets.items():
        out[f"X_{key}"] = X[idx].astype(np.float32)
        out[f"y_{key}"] = y[idx].astype(np.float32)
        out[f"t_{key}"] = np.array(t[idx].strftime("%Y-%m-%d %H:%M"), dtype="U16")  # không lưu dạng object
        print(f"  X_{key:<5} {out[f'X_{key}'].shape}  y_{key:<5} {out[f'y_{key}'].shape}  "
              f"t: {out[f't_{key}'][0]} → {out[f't_{key}'][-1]}")
    assert np.all(np.diff(t[fit_idx]) > pd.Timedelta(0)) and t[fit_idx][-1] < t[val_idx][0], "thứ tự thời gian"
    assert t[val_idx][-1] <= pd.Timestamp(train_end) < t[te_idx][0], "rò rỉ giữa train/val và test"

    path = PROC_DIR / f"supervised_{name}.npz"
    np.savez_compressed(path, **out)
    print(f"Đã lưu {path}")

    # 2 mẫu đầu của tập kiểm tra, giá trị gốc (đảo chuẩn hóa) để kiểm tra cửa sổ
    inv = lambda a: scaler.inverse_transform(a.reshape(-1, 1)).ravel()  # noqa: E731
    print("2 mẫu đầu của tập kiểm tra (µg/m³, giá trị gốc chưa chuẩn hóa):")
    for i in range(2):
        tt = pd.Timestamp(out["t_test"][i])
        xs = inv(out["X_test"][i])
        win = series.loc[tt - pd.Timedelta(hours=LOOKBACK): tt - pd.Timedelta(hours=1)]
        assert np.allclose(xs, win.to_numpy(), atol=1e-3) and np.isclose(inv(out["y_test"][i:i + 1])[0], series[tt], atol=1e-3)
        print(f"  Mẫu {i + 1}: y = {inv(out['y_test'][i:i + 1])[0]:.2f} tại {tt}")
        print(f"    X từ {win.index[0]} đến {win.index[-1]}:")
        print("    " + ", ".join(f"{v:.1f}" for v in xs))


def main() -> None:
    df = pd.read_csv(PROC_DIR / "pm25_hourly_clean.csv", index_col="timestamp", parse_dates=True).asfreq("h")
    df["bad_day"] = df["bad_day"].astype(bool)
    assert df["pm25"].notna().all()
    for name, cfg in EXPERIMENTS.items():
        build(df, name, cfg["train_end"], cfg["test_year"])


if __name__ == "__main__":
    main()
