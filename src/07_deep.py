"""Giai đoạn 7: LSTM, Bi-LSTM, CNN+Bi-LSTM (Keras).

Kiến trúc theo Bảng 1 / Hình 4 của bài (xem CLAUDE.md, Giai đoạn 7).
D7: adam, loss="mae", batch_size=64, tối đa 30 epoch, EarlyStopping(val_loss, patience=5,
    restore_best_weights=True), shuffle=True, activation Conv1D và Dense ẩn = relu, seed cố định.

Chạy:
    python src/07_deep.py --summary                       # in summary() 3 mô hình
    python src/07_deep.py --trial                         # chạy thử 2 epoch LSTM TN1 (+1 epoch Bi-LSTM, CNN+Bi-LSTM) để đo thời gian
    python src/07_deep.py [--models ...] [--exp ...] [--epochs 30] [--seed 42] [--tag ""]
    python src/07_deep.py --skip-train                    # nạp mô hình đã lưu, kiểm tra lại chỉ số (dùng trong notebook)
Đầu ra (chạy đủ): models/<model>_<tn><tag>.keras, results/tables/history_<model>_<tn><tag>.csv,
                  results/predictions/pred_<model>_<tn><tag>.csv, results/tables/metrics_deep<tag>.csv,
                  results/figures/fig_loss_<tn><tag>.png
"""
import argparse
import os
import sys
import time

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import numpy as np
import pandas as pd

from common import (EXPERIMENTS, FIG_DIR, MODEL_DIR, SEED, TAB_DIR, format_metrics, format_paper,
                    inverse_scale, load_supervised, metrics, save_predictions, set_seed)

sys.stdout.reconfigure(encoding="utf-8")

import tensorflow as tf  # noqa: E402
from tensorflow import keras  # noqa: E402
from tensorflow.keras import layers  # noqa: E402

LOOKBACK = 24
BATCH_SIZE = 64
MAX_EPOCHS = 30
PATIENCE = 5
MODEL_NAMES = ["LSTM", "Bi-LSTM", "CNN+Bi-LSTM"]


def build_model(name: str) -> keras.Model:
    inp = keras.Input((LOOKBACK, 1))
    if name == "LSTM":
        layer_list = [layers.LSTM(64), layers.Dropout(0.2), layers.Dense(1)]
    elif name == "Bi-LSTM":
        layer_list = [layers.Bidirectional(layers.LSTM(128, return_sequences=True)), layers.Dropout(0.2),
                      layers.Bidirectional(layers.LSTM(64)), layers.Dropout(0.2), layers.Dense(1)]
    elif name == "CNN+Bi-LSTM":
        layer_list = [layers.Conv1D(256, kernel_size=1, activation="relu"),
                      layers.Bidirectional(layers.LSTM(128, return_sequences=True)),
                      layers.GlobalAveragePooling1D(), layers.Dropout(0.2),
                      layers.Dense(64, activation="relu"), layers.Dense(32, activation="relu"), layers.Dense(1)]
    else:
        raise ValueError(name)
    model = keras.Sequential([inp] + layer_list, name=name.replace("+", "_").replace("-", "_"))
    model.compile(optimizer="adam", loss="mae")
    return model


def file_key(name: str) -> str:
    return name.replace("+", "_").lower()


def prepare(exp: str):
    d = load_supervised(exp)
    return d, {k: d[k][..., None] if k.startswith("X_") else d[k] for k in
               ("X_train", "y_train", "X_val", "y_val", "X_test")}


class EpochTimer(keras.callbacks.Callback):
    def on_train_begin(self, logs=None):
        self.times = []

    def on_epoch_begin(self, epoch, logs=None):
        self._t = time.time()

    def on_epoch_end(self, epoch, logs=None):
        self.times.append(time.time() - self._t)


def fit(name: str, exp: str, epochs: int, seed: int, verbose: int = 2):
    set_seed(seed)
    keras.utils.set_random_seed(seed)
    d, a = prepare(exp)
    model = build_model(name)
    timer = EpochTimer()
    es = keras.callbacks.EarlyStopping(monitor="val_loss", patience=PATIENCE, restore_best_weights=True)
    hist = model.fit(a["X_train"], a["y_train"], validation_data=(a["X_val"], a["y_val"]),
                     epochs=epochs, batch_size=BATCH_SIZE, shuffle=True, callbacks=[es, timer], verbose=verbose)
    return model, hist, timer, d, a


def show_summaries() -> None:
    for name in MODEL_NAMES:
        m = build_model(name)
        m.summary(line_length=90)
        if name == "CNN+Bi-LSTM":
            shapes = [tuple(layer.output.shape) for layer in m.layers]
            print("Kích thước đầu ra từng lớp:", shapes)
            expected = [(None, 24, 256), (None, 24, 256), (None, 256), (None, 256), (None, 64), (None, 32), (None, 1)]
            print("Khớp Hình 4 (Conv1D → BiLSTM → GAP → Dropout → Dense64 → Dense32 → Dense1):", shapes == expected)


def trial() -> None:
    print(f"Số luồng TF: intra={tf.config.threading.get_intra_op_parallelism_threads()} "
          f"inter={tf.config.threading.get_inter_op_parallelism_threads()} (0 = tự động); CPU: {os.cpu_count()}")
    per_epoch = {}
    for name, n_ep in (("LSTM", 2), ("Bi-LSTM", 1), ("CNN+Bi-LSTM", 1)):
        t0 = time.time()
        _, hist, timer, _, a = fit(name, "tn1", n_ep, SEED, verbose=2)
        print(f"{name} TN1: {n_ep} epoch, thời gian từng epoch (s): {[round(t, 1) for t in timer.times]}, "
              f"tổng {time.time() - t0:.1f} s; val_loss cuối {hist.history['val_loss'][-1]:.4f}")
        # epoch đầu có thời gian biên dịch; dùng epoch cuối nếu có ≥ 2
        per_epoch[name] = timer.times[-1]
    n1, n2 = len(load_supervised("tn1")["y_train"]), len(load_supervised("tn2")["y_train"])
    ratio = n2 / n1
    print(f"\nTỷ lệ số mẫu huấn luyện TN2/TN1: {ratio:.3f}")
    total = 0.0
    for name, sec in per_epoch.items():
        t = sec * MAX_EPOCHS * (1 + ratio)
        total += t
        print(f"Ước lượng {name}: {sec:.1f} s/epoch (TN1) × 30 epoch × (TN1 + TN2) ≈ {t / 60:.1f} phút")
    print(f"TỔNG ƯỚC LƯỢNG (tối đa, chưa tính early stopping): {total / 60:.1f} phút")


def run_full(models, exps, epochs: int, seed: int, tag: str) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    TAB_DIR.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for exp in exps:
        histories = {}
        for name in models:
            print(f"\n=== {name} {exp.upper()} (seed {seed}) ===", flush=True)
            t0 = time.time()
            model, hist, timer, d, a = fit(name, exp, epochs, seed, verbose=2)
            t_train = time.time() - t0
            h = pd.DataFrame(hist.history)
            h.index = np.arange(1, len(h) + 1)
            h["epoch_time_s"] = timer.times
            h.to_csv(TAB_DIR / f"history_{file_key(name)}_{exp}{tag}.csv", index_label="epoch")
            best_epoch = int(h["val_loss"].idxmin())
            histories[name] = h
            model.save(MODEL_DIR / f"{file_key(name)}_{exp}{tag}.keras")

            y_true = inverse_scale(d["y_test"], d)
            y_pred = inverse_scale(model.predict(a["X_test"], batch_size=1024, verbose=0).ravel(), d)
            m = metrics(y_true, y_pred)
            print(f"Epoch thực chạy {len(h)}, epoch tốt nhất {best_epoch} (val_loss {h['val_loss'].min():.4f}), "
                  f"thời gian {t_train / 60:.1f} phút")
            print(f"  Tính được: {format_metrics(m)}")
            print(f"  Bài báo  : {format_paper(name, exp)}", flush=True)
            save_predictions(name + tag, exp, d["t_test"], y_true, y_pred)
            rows.append({"model": name, "exp": exp, "seed": seed, "epochs_run": len(h), "best_epoch": best_epoch,
                         "best_val_loss": round(float(h["val_loss"].min()), 5), "time_train_min": round(t_train / 60, 2),
                         "n_eval": len(y_true), **{k: round(v, 4) for k, v in m.items()}})
            pd.DataFrame(rows).to_csv(TAB_DIR / f"metrics_deep{tag}_partial.csv", index=False)

        fig, axes = plt.subplots(1, len(histories), figsize=(5 * len(histories), 3.8), squeeze=False)
        for ax, (name, h) in zip(axes[0], histories.items()):
            ax.plot(h.index, h["loss"], marker="o", ms=3, label="Huấn luyện")
            ax.plot(h.index, h["val_loss"], marker="o", ms=3, label="Kiểm định (val)")
            ax.axvline(h["val_loss"].idxmin(), color="0.5", ls="--", lw=0.8, label="Epoch tốt nhất")
            ax.set_title(name)
            ax.set_xlabel("Epoch")
            ax.set_ylabel("Loss MAE (thang chuẩn hóa)")
            ax.grid(alpha=0.3)
            ax.legend()
        fig.suptitle(f"Đường cong loss – {exp.upper()}" + (f" ({tag.strip('_')})" if tag else ""))
        fig.tight_layout()
        fig.savefig(FIG_DIR / f"fig_loss_{exp}{tag}.png", dpi=150)
        plt.close(fig)

    out = pd.DataFrame(rows)
    out.to_csv(TAB_DIR / f"metrics_deep{tag}.csv", index=False)
    (TAB_DIR / f"metrics_deep{tag}_partial.csv").unlink(missing_ok=True)
    print("\n" + out.to_string(index=False))


def check_saved(models, exps, tag: str) -> None:
    """--skip-train: nạp mô hình đã lưu, dự báo lại tập kiểm tra, so với metrics_deep<tag>.csv (không ghi đè)."""
    ref = pd.read_csv(TAB_DIR / f"metrics_deep{tag}.csv").set_index(["model", "exp"])
    for exp in exps:
        for name in models:
            d, a = prepare(exp)
            model = keras.models.load_model(MODEL_DIR / f"{file_key(name)}_{exp}{tag}.keras")
            y_true = inverse_scale(d["y_test"], d)
            y_pred = inverse_scale(model.predict(a["X_test"], batch_size=1024, verbose=0).ravel(), d)
            m = metrics(y_true, y_pred)
            r = ref.loc[(name, exp)]
            same = all(abs(m[k] - r[k]) < 1e-3 for k in ("R2", "MAE", "RMSE"))
            print(f"{name} {exp.upper()} (mô hình đã lưu): {format_metrics(m)} | khớp metrics_deep{tag}.csv: {same}")
            assert same, f"{name} {exp}: dự báo từ mô hình đã lưu khác kết quả đã ghi"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-train", action="store_true", help="nạp mô hình đã lưu thay vì huấn luyện")
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--trial", action="store_true")
    ap.add_argument("--models", nargs="+", default=MODEL_NAMES, choices=MODEL_NAMES)
    ap.add_argument("--exp", nargs="+", default=list(EXPERIMENTS), choices=list(EXPERIMENTS))
    ap.add_argument("--epochs", type=int, default=MAX_EPOCHS)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--tag", default="", help="hậu tố tên file, ví dụ _seed7")
    args = ap.parse_args()
    print(f"TensorFlow {tf.__version__}, Keras {keras.__version__}")
    if args.summary:
        show_summaries()
    elif args.trial:
        trial()
    elif args.skip_train:
        check_saved(args.models, args.exp, args.tag)
    else:
        run_full(args.models, args.exp, args.epochs, args.seed, args.tag)


if __name__ == "__main__":
    main()
