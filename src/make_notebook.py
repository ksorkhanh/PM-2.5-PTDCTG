"""Tạo (và tùy chọn chạy) notebook tổng hợp pm25_hcmc_reproduction.ipynb gọi lần lượt các script trong src/.

Chạy: python src/make_notebook.py [--execute]
"""
import argparse
import sys
from pathlib import Path

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
NB_PATH = ROOT / "pm25_hcmc_reproduction.ipynb"

SETUP = '''import subprocess, sys, os
from pathlib import Path
import pandas as pd
from IPython.display import Image, display, Markdown

ROOT = Path.cwd()
assert (ROOT / "src").is_dir(), "Hãy mở notebook ở thư mục gốc của dự án"
SKIP_TRAIN = True   # True: nạp mô hình học sâu đã lưu (Giai đoạn 7, 10) thay vì huấn luyện lại (~25 phút trên CPU)
pd.set_option("display.width", 200)

def run(script, *args):
    """Chạy một script trong src/ bằng đúng trình thông dịch của notebook, in toàn bộ đầu ra; dừng nếu lỗi."""
    env = dict(os.environ, PYTHONIOENCODING="utf-8", TF_CPP_MIN_LOG_LEVEL="3")
    p = subprocess.run([sys.executable, script, *args], cwd=ROOT / "src", env=env,
                       capture_output=True, text=True, encoding="utf-8")
    print(p.stdout)
    if p.returncode != 0:
        print(p.stderr[-3000:])
        raise RuntimeError(f"{script} lỗi (mã {p.returncode})")

def show(name, width=900):
    display(Image(filename=str(ROOT / "results" / "figures" / name), width=width))

def table(name):
    return pd.read_csv(ROOT / "results" / "tables" / name)
'''

CELLS = [
    ("md", """# Tái lập bài báo dự báo PM2.5 theo giờ ở TP.HCM

**Bài báo:** Nguyen, T. N. T., Trinh, T. D., Vu, P. C. L. T., & Bao, P. T. (2024). *Statistical and machine learning approaches for estimating pollution of fine particulate matter (PM2.5) in Vietnam.* JEELM 32(4), 292–304. https://doi.org/10.3846/jeelm.2024.22361

Notebook này gọi lần lượt các script trong `src/` (mỗi giai đoạn một script). Mọi con số in ra dưới đây do script tính.
Các lựa chọn khác bài được ghi trong `DECISIONS.md`; báo cáo tổng hợp ở `REPORT.md`.

Đặt `SKIP_TRAIN = False` ở ô dưới nếu muốn huấn luyện lại 3 mô hình học sâu và chạy lại 2 seed bổ sung (khoảng 25 phút trên CPU)."""),
    ("code", SETUP),
    ("md", """## Giai đoạn 1. Tải và ghép dữ liệu
Dữ liệu PM2.5 theo giờ của Đại sứ quán Mỹ tại TP.HCM (bản lưu định dạng AirNow trên GitHub), 2017–2022.
Giá trị hợp lệ: `QC Name == "Valid"` và nồng độ > 0 (giá trị 0 coi là thiếu, xem DECISIONS.md). File đã tải sẽ không tải lại."""),
    ("code", 'run("01_download.py")'),
    ("md", """## Giai đoạn 2. Lọc ngoại lai, ngày xấu, điền thiếu
Ngoại lai: x > 200 µg/m³ (tái lập đúng max theo năm của bài). Ngày có > 10 giờ thiếu là ngày xấu: giữ trong chuỗi nhưng không dùng làm nhãn.
Điền thiếu bằng nội suy tuyến tính theo thời gian. Ô thứ hai chạy phương án Hampel để phân tích độ nhạy."""),
    ("code", 'run("02_clean.py")\nrun("02_clean.py", "--method", "hampel", "--out", "pm25_hourly_clean_hampel.csv")\nshow("fig_outliers_2019-11.png")'),
    ("md", """## Giai đoạn 3. Mô tả dữ liệu (Bảng 2, Hình 5–6)
So sánh thống kê mô tả với Bảng 2 của bài, kiểm định Kruskal–Wallis giữa 5 năm, biến động theo tháng và theo giờ, và mức thấp bất thường tháng 7–9/2021 (giãn cách COVID-19)."""),
    ("code", 'run("03_describe.py")\nshow("fig5_monthly_mean.png")\nshow("fig6_month_hour.png", 1100)'),
    ("md", """## Giai đoạn 4. Dữ liệu học có giám sát
Cửa sổ 24 giờ → giờ kế tiếp. MinMaxScaler fit chỉ trên giai đoạn huấn luyện (tránh rò rỉ). Validation = 10% mẫu cuối của tập huấn luyện."""),
    ("code", 'run("04_prepare.py")'),
    ("md", """## Giai đoạn 5. ARIMA
`auto_arima` chọn bậc trên chuỗi huấn luyện, sau đó dự báo từng bước 1 giờ trên năm kiểm tra với tham số cố định (cập nhật giá trị thực đo sau mỗi giờ). Mất khoảng 3 phút."""),
    ("code", 'run("05_arima.py")'),
    ("md", "## Giai đoạn 6. Hồi quy tuyến tính và Rừng ngẫu nhiên\nSiêu tham số theo Bảng 1 của bài, không Grid Search."),
    ("code", 'run("06_lr_rf.py")'),
    ("md", """## Giai đoạn 7. LSTM, Bi-LSTM, CNN+Bi-LSTM
Kiến trúc theo Bảng 1 / Hình 4. Adam, loss MAE, batch 64, tối đa 30 epoch, early stopping (patience 5).
Với `SKIP_TRAIN = True`, ô này nạp các mô hình đã lưu trong `models/` và kiểm tra dự báo khớp với kết quả đã ghi."""),
    ("code", 'run("07_deep.py", "--summary")\nif SKIP_TRAIN:\n    run("07_deep.py", "--skip-train")\nelse:\n    run("07_deep.py")\ndisplay(table("metrics_deep.csv"))\nshow("fig_loss_tn1.png", 1100)\nshow("fig_loss_tn2.png", 1100)'),
    ("md", """## Giai đoạn 8. Đánh giá tổng hợp (Bảng 3, Hình 8–9)
So sánh 6 mô hình với số của bài và với mốc "giờ sau = giờ trước"; sai số ở giờ > 50 µg/m³; sai số theo tháng năm 2021; độ nhạy theo tập giờ đánh giá."""),
    ("code", 'run("08_evaluate.py")\nshow("fig8_scatter.png", 1200)\nshow("fig9_daily_2021.png", 1100)'),
    ("md", """## Giai đoạn 9. VN_AQI (Hình 7, 10, 11)
Hàm Nowcast và VN_AQI theo Quyết định 1459/QĐ-TCMT; test đơn vị với giá trị tính tay và ví dụ mẫu của Quyết định.
AQI giờ và ngày từ nồng độ thực đo và dự báo CNN+Bi-LSTM."""),
    ("code", 'p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=ROOT,\n                   capture_output=True, text=True, encoding="utf-8")\nprint(p.stderr[-2500:])\nassert p.returncode == 0, "test đơn vị lỗi"\nrun("09_aqi.py")\nshow("fig7_aqi_month_hour.png")\nshow("fig10_aqi_confusion_tn1.png", 650)\nshow("fig10_aqi_confusion_tn2.png", 650)\nshow("fig11_aqi_monthly_tn1.png", 1100)\nshow("fig11_aqi_monthly_tn2.png", 1100)'),
    ("md", """## Giai đoạn 10. Độ ổn định theo seed
CNN+Bi-LSTM ở TN1 với seed 42, 7, 123. So độ dao động của RMSE và R² với chênh lệch giữa các mô hình."""),
    ("code", 'if not SKIP_TRAIN:\n    for s in (7, 123):\n        run("07_deep.py", "--models", "CNN+Bi-LSTM", "--exp", "tn1", "--seed", str(s), "--tag", f"_seed{s}")\nelse:\n    for s in (7, 123):\n        run("07_deep.py", "--skip-train", "--models", "CNN+Bi-LSTM", "--exp", "tn1", "--tag", f"_seed{s}")\nrun("10_stability.py")'),
    ("md", "## Kết luận\nXem `REPORT.md` để đọc phần trả lời hai mục tiêu của bài, các chỗ khác bài và hạn chế."),
]


def build() -> nbformat.NotebookNode:
    nb = new_notebook()
    nb.cells = [new_markdown_cell(src) if kind == "md" else new_code_cell(src) for kind, src in CELLS]
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3 (.venv)", "language": "python"}
    nb.metadata["language_info"] = {"name": "python"}
    return nb


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true")
    args = ap.parse_args()
    nb = build()
    if args.execute:
        from nbclient import NotebookClient
        NotebookClient(nb, timeout=1800, kernel_name="python3", resources={"metadata": {"path": str(ROOT)}}).execute()
        print("Notebook chạy từ đầu đến cuối không lỗi.")
    nbformat.write(nb, NB_PATH)
    print(f"Đã lưu {NB_PATH}")


if __name__ == "__main__":
    main()
