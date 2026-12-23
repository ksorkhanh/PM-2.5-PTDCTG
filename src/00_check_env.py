"""Giai đoạn 0: kiểm tra môi trường (phiên bản thư viện, CPU, GPU)."""
import os
import platform
import sys
import warnings

sys.stdout.reconfigure(encoding="utf-8")
warnings.filterwarnings("ignore")
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import numpy, pandas, scipy, matplotlib, sklearn, statsmodels, pmdarima  # noqa: E401
import tensorflow as tf

print(f"Python      : {sys.version.split()[0]} ({platform.platform()})")
for mod in (numpy, pandas, scipy, matplotlib, sklearn, statsmodels, pmdarima, tf):
    print(f"{mod.__name__:<12}: {mod.__version__}")
print(f"keras       : {tf.keras.__version__ if hasattr(tf.keras, '__version__') else 'n/a'}")
print(f"Số CPU logic: {os.cpu_count()}")
gpus = tf.config.list_physical_devices("GPU")
print(f"GPU TensorFlow nhìn thấy: {len(gpus)} {gpus}")

# Kiểm tra nhanh pmdarima chạy được với numpy hiện tại
from pmdarima import auto_arima
m = auto_arima(numpy.random.default_rng(0).normal(size=200).cumsum(), d=1,
               seasonal=False, stepwise=True, suppress_warnings=True)
print(f"pmdarima auto_arima thử: OK, order={m.order}")
