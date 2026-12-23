# Nhật ký tiến độ

## Giai đoạn 0. Môi trường (22/12/2026)

**Đã làm:**
- Tạo môi trường ảo: `py -3.12 -m venv .venv`
- Cài thư viện: `pip install numpy pandas scipy matplotlib scikit-learn statsmodels pmdarima tensorflow`
- Ghi phiên bản: `pip freeze > requirements.txt` (54 gói)
- Tạo cây thư mục `src/ data/raw/ data/processed/ models/ results/tables/ results/figures/`
- Viết và chạy `src/00_check_env.py`: in phiên bản, số CPU, GPU, và chạy thử `auto_arima`

**File tạo ra/sửa:** `.venv/`, `requirements.txt`, `src/00_check_env.py`, `DECISIONS.md`, `PROGRESS.md`

**Kết quả chính** (nguồn: `src/00_check_env.py`, `nvidia-smi`):
- Python 3.12.9; numpy 2.5.5; pandas 3.1.2; scipy 1.18.1; matplotlib 3.11.2; scikit-learn 1.10.0; statsmodels 0.15.0; pmdarima 2.1.1; tensorflow 2.22.1 (keras 3.16.0)
- CPU: Intel i7-12700H, 14 lõi, 20 luồng logic
- GPU: NVIDIA RTX 3050 Ti Laptop 4 GB có trên máy, nhưng TensorFlow **không nhìn thấy** (0 GPU)
- `auto_arima` chạy thử được với numpy 2.x

**Vấn đề / chưa xong:**
- TensorFlow trên Windows gốc chỉ chạy CPU. Muốn dùng GPU phải chuyển sang WSL2. Cần người duyệt quyết định; ước lượng thời gian thật sẽ có ở CHECKPOINT 7a.
- scikit-learn 1.10 (≥ 1.9): phải kiểm tra `coef_` của LR đủ 24 hệ số (đã ghi trong hướng dẫn Giai đoạn 6).

**Trạng thái duyệt:** Đã duyệt (22/12/2026). Người duyệt đồng ý chạy TensorFlow trên CPU.

## Giai đoạn 1. Tải và ghép dữ liệu (22/12/2026)

**Đã làm:**
- Viết và chạy `python src/01_download.py`: tải 6 file YTD 2017–2022 từ GitHub, đọc `Date (LT)` theo `%Y-%m-%d %I:%M %p`, ghép, bỏ trùng thời gian, cắt 2018-01-01 00:00 → 2022-12-31 23:00, giữ `Raw Conc.` khi QC = Valid và ≥ 0, `asfreq("h")`.
- Kiểm tra các dòng trùng thời gian.

**File tạo ra/sửa:**
- `data/raw/HoChiMinhCity_PM2.5_2017_YTD.csv` … `_2022_YTD.csv` (6 file gốc)
- `data/processed/pm25_hourly_raw.csv` (cột `pm25_raw`)
- `results/tables/stage1_valid_by_month.csv`
- `src/01_download.py`

**Kết quả chính** (nguồn: `src/01_download.py`):
- Tổng số giờ 43.824; số giờ hợp lệ 40.878; tỷ lệ thiếu 6,72% (khớp đối chiếu). Bài báo ghi ~3%.
- QC Name trong 2018–2022: Valid 41.019; Invalid 2.330; Missing 60; Suspect 7.
- Trung bình theo giờ: 2018: 26,40; 2019: 25,86; 2020: 23,10; 2021: 22,09; 2022: 23,52 (khớp).
- Tỷ lệ thiếu theo năm: 2018: 3,06%; 2019: 5,72%; 2020: 1,38%; 2021: 5,16%; 2022: 18,31%.
- 10 tháng thiếu > 10%: 12/2018 (13,2%), 3/2019 (12,4%), 11/2019 (26,5%), 10/2021 (36,0%), 11/2021 (10,1%), 7/2022 (37,2%), 9/2022 (15,4%), 10/2022 (58,5%), 11/2022 (71,3%), 12/2022 (24,1%).

**Vấn đề / chưa xong:**
- 3 cặp dòng trùng lúc 03:00 vào ngày đổi giờ mùa hè của Mỹ (2017, 2018, 2019); giờ 02:00 cùng ngày bị thiếu. Đang giữ dòng đầu → 02:00 của 11/03/2018 và 10/03/2019 là NaN. Chờ người duyệt quyết định có gán dòng đầu sang 02:00 không (thêm 2 giờ hợp lệ, số giờ hợp lệ sẽ thành 40.880).
- Năm 2022 (tập kiểm tra TN2) thiếu nhiều, nhất là tháng 10–11.

**Trạng thái duyệt:** Đã duyệt (22/12/2026). Giữ cách xử lý dòng trùng (giữ dòng đầu).

## Giai đoạn 2. Lọc ngoại lai, điền thiếu, đánh dấu ngày xấu (22/12/2026)

**Đã làm:**
- Viết và chạy `python src/02_clean.py`: Hampel (D1) → quy tắc đỉnh đơn (D1b) → đếm ngày xấu → nội suy theo thời gian (D2) → cột `bad_day` (D3) → hình tuần có đỉnh.
- Lần chạy đầu Hampel ra 295 giờ (≠ 337). Thử 2 cách tính MAD trượt (script nháp trong scratchpad); chọn cách cho đúng 337.
- Đối chiếu max sau lọc với bài; thử thêm Hampel k = 7, 10, 15 và ngưỡng tuyệt đối > 200 để có đề xuất (không áp dụng).

**File tạo ra/sửa:**
- `src/02_clean.py`
- `data/processed/pm25_hourly_clean.csv` (43.824 × 4: `pm25_raw, pm25_clean, pm25, bad_day`)
- `results/tables/stage2_outliers.csv` (339 giờ bị loại, kèm quy tắc), `results/tables/stage2_bad_days.csv`
- `results/figures/fig_outliers_2019-11.png`

**Kết quả chính** (nguồn: `src/02_clean.py`):
- Hampel loại 337 giờ (2018: 59; 2019: 90; 2020: 68; 2021: 68; 2022: 52). Khớp đối chiếu.
- D1b bắt 2 giờ: 08/11/2019 16:00 = 437 (trước 109, sau 99); 19:00 = 377 (trước 110, sau 108). Tổng loại 339 giờ.
- Max sau lọc: 155 / 126 / 132 / 154 / 132; bài: 168 / 196 / 132 / 167 / 147. Chỉ 2020 khớp.
- Ngày xấu 115 (2018: 7; 2019: 20; 2020: 2; 2021: 18; 2022: 68), 2.760 giờ. Khớp đối chiếu.
- NaN trước điền 3.285, sau điền 0.
- So sánh phương án (lệnh kiểm tra riêng): Hampel k=7: 116 giờ, max 255/437/132/154/132; k=10: 30 giờ; k=15: 9 giờ; ngưỡng > 200: 5 giờ, max 168/196/132/167/147 (khớp bài cả 5 năm). Số ngày xấu luôn là 115.

**Vấn đề / chưa xong:**
- Hampel 5×MAD loại cả các đỉnh thật mà bài giữ lại → max lệch bài ở 4/5 năm, và loại bớt các giờ ô nhiễm cao (trung vị giá trị bị loại 59 µg/m³). Cần người duyệt chọn: giữ D1, hay đổi sang ngưỡng > 200 (hoặc kết hợp).
- Cảnh báo: năm 2022 (tập kiểm tra TN2) có 68 ngày xấu (1.632 giờ bị loại khỏi nhãn).

**Cập nhật sau quyết định của người duyệt (22/12/2026): đổi D1 sang ngưỡng > 200 µg/m³**
- Sửa `src/02_clean.py`: thêm `--method threshold|hampel` (mặc định `threshold`) và `--out`. Bỏ D1b khỏi phương án mặc định (ngưỡng > 200 đã bắt cả 437 và 377).
- Chạy `python src/02_clean.py` → ghi đè `data/processed/pm25_hourly_clean.csv`, `results/tables/stage2_outliers.csv`, `stage2_bad_days.csv`, hình `fig_outliers_2019-11.png`.
- Chạy `python src/02_clean.py --method hampel --out pm25_hourly_clean_hampel.csv` → bản Hampel + D1b để phân tích độ nhạy: `data/processed/pm25_hourly_clean_hampel.csv`, `results/tables/stage2_outliers_hampel.csv`, `stage2_bad_days_hampel.csv`.
- Kết quả phương án mặc định (nguồn: `src/02_clean.py`):
  - Loại 5 giờ: 11/05/2018 13:00 = 255 (trước 143, sau 15); 27/10/2019 05:00 = 346 (trước 95, sau 202); 27/10/2019 06:00 = 202 (trước 346, sau 66); 08/11/2019 16:00 = 437; 08/11/2019 19:00 = 377.
  - Max sau lọc: 168 / 196 / 132 / 167 / 147, khớp bài cả 5 năm.
  - Ngày xấu 115 (7 / 20 / 2 / 18 / 68), 2.760 giờ. NaN trước điền 2.951, sau điền 0.
- Hạn chế cần ghi trong báo cáo: ngưỡng 200 được chọn ngược từ max của bài, không phải từ lý thuyết.

**Trạng thái duyệt:** Đã duyệt (22/12/2026). Người duyệt yêu cầu cập nhật D1/D1b trong `CLAUDE.md` (Phụ lục D và ghi chú ở mục 2a) — đã làm.

## Giai đoạn 3. Mô tả dữ liệu (22/12/2026)

**Đã làm:**
- Viết và chạy `python src/03_describe.py`: Bảng 2 (TB 24 giờ và theo giờ, trên `pm25_clean`, trước điền thiếu), Kruskal–Wallis trên TB 24 giờ giữa 5 năm, Hình 5, Hình 6, trung bình tháng 7–9.
- Kiểm tra thêm (lệnh riêng): số giờ = 0 và ảnh hưởng của việc bỏ giá trị 0 lên min.
- Hình 7 để sau Giai đoạn 9.

**File tạo ra/sửa:**
- `src/03_describe.py`
- `results/tables/table2_descriptive.csv` (tính được, bài báo, chênh lệch, chênh lệch %), `stage3_monthly_mean.csv`, `stage3_month_hour_mean.csv`
- `results/figures/fig5_monthly_mean.png`, `results/figures/fig6_month_hour.png`

**Kết quả chính** (nguồn: `src/03_describe.py`):
- Bảng 2: mean, median, max gần như khớp (max khớp mọi năm trừ TB 24 giờ 2019: 92,62 so với 98,32). 14 ô lệch > 5%, đều ở cột min (6 ô min theo giờ: 0 so với 1) và SD TB 24 giờ 2019 (13,70 so với 12,36), SD giờ 2022 (14,35 so với 13,44).
- Có 56 giờ = 0 (2018: 20; 2019: 14; 2020: 10; 2021: 9; 2022: 3). Nếu bỏ 0: min giờ = 1 (khớp bài), min TB 24 giờ 2019 = 3,25 (khớp bài).
- Kruskal–Wallis: H = 35,968, p = 2,94e-07 → **khác bài** (bài p > 0,05). Trung vị TB 24 giờ: 23,42 / 22,75 / 20,94 / 19,85 / 20,75.
- Tháng cao nhất: 1 (35,7); thấp nhất: 8 (17,9); mùa khô (11–2) cao, mùa mưa (6–9) thấp.
- Theo giờ trong ngày: thấp nhất 1h (20,5), đỉnh 8h (31,0); 9h = 29,7 (bài: thấp nhất 1–2h, đỉnh 9h). Tháng 1: đỉnh 9h (51,4).
- TB tháng 7–9: 2018: 18,46; 2019: 22,01; 2020: 19,40; **2021: 12,64** (7: 12,83; 8: 13,60; 9: 11,44); 2022: 18,59 → xác nhận mức thấp bất thường thời giãn cách.

**Vấn đề / chưa xong:**
- Kruskal–Wallis cho p rất nhỏ, trái với bài. Với ~350 ngày/năm, kiểm định đủ mạnh để phát hiện chênh lệch trung vị ~3,5 µg/m³; kết luận p > 0,05 của bài khó tái lập.
- Đề xuất (chưa áp dụng): coi giá trị 0 là thiếu ở Giai đoạn 1 → khớp min của bài; số giờ hợp lệ giảm 56. Chờ người duyệt.
- Hình 7 và đối chiếu lệch trục giờ: làm ở Giai đoạn 9.

**Cập nhật sau quyết định của người duyệt (22/12/2026): coi giá trị 0 là thiếu, chạy lại Giai đoạn 1–3**
- Sửa `src/01_download.py`: `valid = (QC Name == "Valid") & (raw > 0)`. Chạy lại `01_download.py`, `02_clean.py`, `02_clean.py --method hampel --out pm25_hourly_clean_hampel.csv`, `03_describe.py` (ghi đè mọi file đầu ra của Giai đoạn 1–3).
- Giai đoạn 1 (nguồn: `src/01_download.py`): hợp lệ 40.822; thiếu 6,85%; TB giờ 26,46 / 25,91 / 23,12 / 22,11 / 23,53; vẫn 10 tháng thiếu > 10% (cùng các tháng như trước).
- Giai đoạn 2 (nguồn: `src/02_clean.py`): ngưỡng > 200 vẫn loại 5 giờ; max vẫn 168 / 196 / 132 / 167 / 147; **ngày xấu 116** (2018: 7; 2019: 20; **2020: 3**; 2021: 18; 2022: 68), 2.784 giờ — ngày mới là 12/09/2020 (4 giờ = 0 → 13 giờ thiếu). NaN trước điền 3.007. Bản Hampel: 338 giờ.
- Giai đoạn 3 (nguồn: `src/03_describe.py`): ô lệch > 5% giảm từ 14 xuống 7; min giờ = 1,00 mọi năm (khớp); min TB 24 giờ 2019 = 3,25 (khớp); mean TB 24 giờ cả giai đoạn 24,32 (khớp). Còn lệch: min TB 24 giờ 2018 (4,27 so với 3,40), 2020 (1,56 so với 7,46), 2022 (8,42 so với 7,29), cả giai đoạn (1,56 so với 3,25); SD TB 24 giờ 2019 (13,67 so với 12,36); max TB 24 giờ 2019 (92,62 so với 98,32); SD giờ 2022 (14,35 so với 13,44).
- Kruskal–Wallis: H = 36,465, p = 2,32e-07 (vẫn khác bài). Giờ đỉnh 8h (31,1), thấp nhất 1h (20,5); tháng 1 đỉnh 9h (51,4). TB tháng 7–9/2021 = 12,67.

**Trạng thái duyệt:** Đã duyệt (22/12/2026), kèm yêu cầu coi giá trị 0 là thiếu — đã áp dụng và chạy lại.

## Giai đoạn 4. Chuẩn bị dữ liệu học có giám sát (22/12/2026)

**Đã làm:**
- Viết và chạy `python src/04_prepare.py`: MinMaxScaler fit trên giai đoạn huấn luyện (D4) → cửa sổ 24 giờ → bỏ mẫu có t thuộc ngày xấu (D3) → tách 10% mẫu cuối làm validation → lưu `.npz`.
- Script tự kiểm tra (assert): thứ tự thời gian, không rò rỉ train/val ↔ test, cửa sổ và nhãn của 2 mẫu kiểm tra đầu khớp chuỗi `pm25` gốc.

**File tạo ra/sửa:** `src/04_prepare.py`, `data/processed/supervised_tn1.npz`, `data/processed/supervised_tn2.npz`

**Kết quả chính** (nguồn: `src/04_prepare.py`):
- TN1: scaler fit trên 26.304 giờ (min 1,00, max 196,00). X_train (23.004, 24); X_val (2.556, 24) từ 16/09/2020 12:00; X_test (8.328, 24). Bỏ do ngày xấu: train 720 (30 ngày), test 432 (18 ngày).
- TN2: scaler fit trên 35.064 giờ (min 1,00, max 196,00). X_train (30.499, 24); X_val (3.389, 24) từ 25/07/2021 19:00; X_test (7.128, 24). Bỏ do ngày xấu: train 1.152 (48 ngày), test 1.632 (68 ngày).
- Mẫu kiểm tra đầu TN1: y(01/01/2021 00:00) = 19, X = 31/12/2020 00:00–23:00 (18, 16, 14, …, 18, 21). Mẫu 2 dịch 1 giờ, phần tử cuối = 19.
- Mẫu kiểm tra đầu TN2: y(01/01/2022 00:00) = 20, X = 31/12/2021 00:00–23:00 (28, 4, 12, …, 23, 19). Mẫu 2: y = 25.

**Vấn đề / chưa xong:**
- Validation TN2 (25/07–31/12/2021) chứa giai đoạn giãn cách tháng 7–9/2021 (nồng độ thấp bất thường) → early stopping có thể bị ảnh hưởng. Ghi nhận, không đổi.

**Trạng thái duyệt:** Đã duyệt (22/12/2026).

## Giai đoạn 5. ARIMA (22/12/2026)

**Đã làm:**
- Đo thời gian fit thử: ARIMA(1,1,1) 4,2 s; ARIMA(3,1,3) 5,8 s → ước lượng < 5 phút mỗi thí nghiệm, chạy luôn.
- Viết `src/common.py` và `src/05_arima.py`; chạy `python src/05_arima.py` (log: `logs/05_arima.log`).
- Lần chạy đầu lỗi khi đọc `.npz` (mảng thời gian kiểu object) → sửa `04_prepare.py`, chạy lại Giai đoạn 4 (kích thước không đổi) và Giai đoạn 5.

**File tạo ra/sửa:** `src/common.py`, `src/05_arima.py`, `src/04_prepare.py` (sửa), `data/processed/supervised_tn*.npz` (tạo lại), `models/arima_tn1_summary.txt`, `models/arima_tn2_summary.txt`, `results/predictions/pred_arima_tn1.csv`, `pred_arima_tn2.csv`, `results/tables/metrics_arima.csv`, `logs/05_arima.log`

**Kết quả chính** (nguồn: `src/05_arima.py`, `results/tables/metrics_arima.csv`):
- Bậc chọn được: TN1 ARIMA(5,1,1), TN2 ARIMA(5,1,1), không drift. AIC 189.876,3 / 251.089,5.
- Thời gian: auto_arima 71,7 s / 101,5 s; fit + dự báo 1 bước 3,3 s / 5,3 s.
- TN1 (8.328 giờ): R² 0,702 | MAE 5,56 | MSE 64,8 | RMSE 8,05 | MAPE 34,7%. Bài: 0,64 | 6,00 | 77,7 | 8,82 | 41%.
- TN2 (7.128 giờ): R² 0,610 | MAE 6,08 | MSE 80,0 | RMSE 8,94 | MAPE 34,8%. Bài: 0,58 | 5,55 | 73,1 | 8,55 | 30%.
- Tương quan giữa dự báo và giá trị giờ trước: 0,987 (cả hai TN).

**Vấn đề / chưa xong:**
- p = 5 nằm ở biên trên của khoảng tìm (max_p = 5); bậc tối ưu thực có thể cao hơn nhưng giữ đúng Bảng 1.
- TN1 tốt hơn bài; TN2 R² cao hơn nhưng MAE/RMSE/MAPE kém hơn bài.

**Trạng thái duyệt:** Đã duyệt (22/12/2026).

## Giai đoạn 6. LR và RF (22/12/2026)

**Đã làm:**
- Viết và chạy `python src/06_lr_rf.py` (log: `logs/06_lr_rf.log`): LR và RF theo Bảng 1, huấn luyện trên train + val đã chuẩn hóa, đảo chuẩn hóa dự báo rồi tính 5 chỉ số; kiểm tra `coef_` của LR đủ 24 hệ số.

**File tạo ra/sửa:** `src/06_lr_rf.py`, `models/lr_tn1.joblib`, `models/rf_tn1.joblib`, `models/lr_tn2.joblib`, `models/rf_tn2.joblib`, `results/predictions/pred_lr_tn*.csv`, `pred_rf_tn*.csv`, `results/tables/metrics_lr_rf.csv`, `logs/06_lr_rf.log`

**Kết quả chính** (nguồn: `src/06_lr_rf.py`, `results/tables/metrics_lr_rf.csv`):
- LR có đủ 24 hệ số; hệ số lớn nhất ở lag t−1 (0,657 / 0,653), rồi t−2 (0,130 / 0,127).
- Thời gian huấn luyện: LR 0,01 s; RF 0,9 s (TN1) / 1,1 s (TN2).
- TN1 LR: R² 0,705 | MAE 5,56 | MSE 64,2 | RMSE 8,01 | MAPE 35,8% (bài 0,70 | 5,65 | 66,4 | 8,15 | 40%).
- TN1 RF: R² 0,700 | MAE 5,56 | MSE 65,2 | RMSE 8,07 | MAPE 36,2% (bài 0,69 | 5,64 | 66,7 | 8,17 | 40%).
- TN2 LR: R² 0,618 | MAE 6,03 | MSE 78,4 | RMSE 8,86 | MAPE 34,6% (bài 0,61 | 5,47 | 68,8 | 8,29 | 30%).
- TN2 RF: R² 0,615 | MAE 5,99 | MSE 79,0 | RMSE 8,89 | MAPE 34,5% (bài 0,62 | 5,44 | 67,2 | 8,20 | 30%).

**Vấn đề / chưa xong:**
- TN1 khớp bài rất sát (R² chênh ≤ 0,01). TN2: R² khớp nhưng MAE cao hơn bài ~0,5–0,6 và MSE cao hơn ~10–12 ở cả 3 mô hình đã chạy (ARIMA, LR, RF), MAPE lại cao hơn bài ~5 điểm → lệch có hệ thống, nhiều khả năng do tập giờ đánh giá năm 2022 khác bài (68 ngày xấu bị bỏ; bài không nói rõ cách xử lý). Sẽ phân tích ở Giai đoạn 8.

**Trạng thái duyệt:** Đã duyệt (22/12/2026).

## Giai đoạn 7. LSTM, Bi-LSTM, CNN+Bi-LSTM (22/12/2026)

### 7a. Kiểm tra kiến trúc và chạy thử

**Đã làm:**
- Viết `src/07_deep.py` (chế độ `--summary`, `--trial`, chạy đủ; có `--seed`, `--tag` cho Giai đoạn 10).
- `python src/07_deep.py --summary` (log `logs/07a_summary.log`); `python src/07_deep.py --trial` (log `logs/07a_trial.log`).

**File tạo ra/sửa:** `src/07_deep.py`, `logs/07a_summary.log`, `logs/07a_trial.log`

**Kết quả chính** (nguồn: `src/07_deep.py`):
- Tham số: LSTM 16.961; Bi-LSTM 297.601; CNN+Bi-LSTM 413.313.
- CNN+Bi-LSTM: (None, 24, 256) → (None, 24, 256) → (None, 256) → Dropout (None, 256) → (None, 64) → (None, 32) → (None, 1): khớp Hình 4 (True).
- Thời gian mỗi epoch ở TN1 (CPU, 360 batch): LSTM 2,4 s (epoch 1) và 1,5 s (epoch 2); Bi-LSTM 10,2 s; CNN+Bi-LSTM 7,3 s (epoch 1, gồm thời gian biên dịch).
- Ước lượng tối đa (30 epoch × TN1 + TN2, TN2 nhiều mẫu hơn 1,326 lần): LSTM 1,7 phút; Bi-LSTM 11,8 phút; CNN+Bi-LSTM 8,5 phút; **tổng ≈ 22 phút** (chưa tính early stopping).

**Vấn đề / chưa xong:** chờ duyệt để chạy đủ.

**Trạng thái duyệt:** Đã duyệt (22/12/2026): chạy đủ 30 epoch.

### 7b. Huấn luyện đầy đủ

**Đã làm:**
- `python src/07_deep.py` (3 mô hình × 2 TN, seed 42, tối đa 30 epoch; log `logs/07b_full.log`). Tổng thời gian thực ≈ 16,6 phút.

**File tạo ra/sửa:** `models/lstm_tn*.keras`, `bi-lstm_tn*.keras`, `cnn_bi-lstm_tn*.keras`; `results/tables/history_<model>_<tn>.csv` (6 file); `results/tables/metrics_deep.csv`; `results/predictions/pred_lstm|bi-lstm|cnn_bi-lstm_tn*.csv`; `results/figures/fig_loss_tn1.png`, `fig_loss_tn2.png`

**Kết quả chính** (nguồn: `src/07_deep.py`, `results/tables/metrics_deep.csv`):

| Mô hình | TN | Epoch chạy | Epoch tốt nhất | Thời gian (phút) | R² | MAE | MSE | RMSE | MAPE |
|---|---|---|---|---|---|---|---|---|---|
| LSTM | TN1 | 19 | 14 | 0,49 | 0,707 | 5,45 | 63,8 | 7,99 | 33,4% |
| Bi-LSTM | TN1 | 9 | 4 | 1,20 | 0,707 | 5,52 | 63,8 | 7,99 | 35,9% |
| CNN+Bi-LSTM | TN1 | 20 | 15 | 3,08 | 0,709 | 5,49 | 63,3 | 7,96 | 35,8% |
| LSTM | TN2 | 9 | 4 | 1,39 | 0,612 | 5,98 | 79,6 | 8,92 | 32,7% |
| Bi-LSTM | TN2 | 10 | 5 | 6,09 | 0,615 | 5,95 | 79,0 | 8,89 | 32,8% |
| CNN+Bi-LSTM | TN2 | 12 | 7 | 4,35 | 0,615 | 5,98 | 79,0 | 8,89 | 32,9% |

- Bài (TN1): LSTM 0,70 / 5,51 / 65,8 / 8,11 / 37%; Bi-LSTM 0,70 / 5,51 / 65,6 / 8,09 / 37%; CNN+Bi-LSTM 0,70 / 5,52 / 65,4 / 8,08 / 37%.
- Bài (TN2): LSTM 0,62 / 5,36 / 68,4 / 8,27 / 29%; Bi-LSTM 0,62 / 5,38 / 68,6 / 8,28 / 29%; CNN+Bi-LSTM 0,62 / 5,37 / 67,5 / 8,21 / 29%.

**Vấn đề / chưa xong:**
- Mọi mô hình dừng sớm (9–20 epoch); val_loss gần như phẳng sau vài epoch → cải thiện nhỏ.
- val_loss thấp hơn loss huấn luyện ở cả hai TN: do Dropout chỉ bật khi huấn luyện, và giai đoạn val có nồng độ thấp hơn (TN2: chứa tháng giãn cách 7–9/2021).
- TN2 lệch bài cùng kiểu như ARIMA/LR/RF (MAE cao hơn ~0,6, MSE cao hơn ~11) → do tập đánh giá 2022, không do mô hình.

**Trạng thái duyệt:** Đã duyệt (22/12/2026).

## Giai đoạn 8. Đánh giá tổng hợp (22/12/2026)

**Đã làm:**
- Viết và chạy `python src/08_evaluate.py` (log `logs/08_evaluate.log`): Bảng 3 + mốc giờ trước, thứ hạng, lệch bài > 10%, sai số ở giờ > 50 µg/m³, MAE/MAPE theo tháng 2021, độ nhạy theo tập giờ đánh giá, Hình 8, Hình 9.
- Lần chạy đầu: số giờ > 50 lệch giữa mô hình do làm tròn float32 → sửa, chạy lại.

**File tạo ra/sửa:** `src/08_evaluate.py`; `results/tables/metrics_table.csv`, `metrics_high_pm.csv`, `metrics_monthly_2021.csv`, `metrics_eval_set_sensitivity.csv`; `results/figures/fig8_scatter.png`, `fig9_daily_2021.png`

**Kết quả chính** (nguồn: `src/08_evaluate.py`, `logs/08_evaluate.log`):
- Mốc giờ trước: TN1 R² 0,656 / MAE 5,89 / RMSE 8,65 / MAPE 35,8%; TN2 R² 0,541 / 6,51 / 9,71 / 36,5%.
- Các mô hình hơn mốc: TN1 ΔR² +0,045…+0,053, RMSE giảm 6,7–8,0%, MAE giảm 5,6–7,5%; TN2 ΔR² +0,069…+0,077, RMSE giảm 7,9–8,7%.
- Thứ hạng RMSE TN1: CNN+Bi-LSTM < Bi-LSTM < LSTM < LR < ARIMA < RF (bài: … < LR < RF < ARIMA) → 4 hạng đầu giống bài. TN2: LR < Bi-LSTM < RF < CNN+Bi-LSTM < LSTM < ARIMA (bài: RF < CNN+Bi-LSTM < LSTM < Bi-LSTM < LR < ARIMA) → chỉ ARIMA cuối giống bài. Chênh RMSE giữa 5 mô hình (trừ ARIMA) ≤ 0,11 (TN1) và ≤ 0,06 (TN2).
- Lệch bài > 10%: TN1 có 3 (ARIMA MSE −16,7%, MAPE −15,4%; LR MAPE −10,4%); TN2 có 16 (MAE +10–12%, MSE +14–18%, MAPE +13–16% ở hầu hết mô hình).
- Độ nhạy LR TN2: bỏ ngày xấu R² 0,618 / MAE 6,03 / MSE 78,4 / MAPE 34,6%; mọi giờ có số đo 0,611 / 6,06 / 80,0 / 34,7%; mọi giờ kể cả nội suy (8.760 giờ) 0,687 / 5,16 / 66,8 / 29,0% (bài 0,61 / 5,47 / 68,8 / 30%).
- Giờ > 50 µg/m³ (TN1 400 giờ, TN2 367 giờ): mọi mô hình đoán thấp, sai số có dấu −11,9 đến −15,1 µg/m³, 75–89% số giờ bị đoán thấp; MAE 15,3–17,6. Mốc giờ trước: MAE 14,02 (TN1) / 15,94 (TN2), sai số có dấu −7,5 / −7,9 → **ở giờ ô nhiễm cao, mốc giờ trước có MAE thấp hơn mọi mô hình**.
- MAPE theo tháng 2021 (CNN+Bi-LSTM): tháng 7–9 = 50,7%, các tháng khác = 30,4%; tháng 7–9 chiếm 26,5% số giờ nhưng 37,6% tổng sai số tương đối. MAE tháng 7–9 lại thấp nhất (3,9–4,6) → MAPE cao do nồng độ thấp (TB 11,5–13,6).

**Vấn đề / chưa xong:**
- Lệch TN2 chưa giải thích trọn: tính cả giờ nội suy làm MAE/MSE/MAPE gần bài hơn nhưng R² lại cao hơn bài nhiều (0,687 so với 0,61) → bài có thể dùng một tập đánh giá khác cả hai cách.

**Trạng thái duyệt:** Đã duyệt (22/12/2026).

## Giai đoạn 9. VN_AQI (22/12/2026)

**Đã làm:**
- Tìm và đọc văn bản gốc QĐ 1459/QĐ-TCMT (PDF cem.gov.vn; trích chữ bằng pypdf trong môi trường tạm ở scratchpad), đối chiếu Phụ lục C.
- Viết `src/aqi.py` (nowcast_pm25, vn_aqi_pm25, aqi_level, daily_mean_qd1459) và `tests/test_aqi.py` (8 test). Lần đầu 1 test sai do mình tính tay nhầm (0,5¹² thay vì 0,5¹¹) → sửa test, code không đổi; chạy `python -m unittest discover -s tests -v`: 8/8 OK (log `logs/09_unittest.log`).
- Viết và chạy `python src/09_aqi.py` (log `logs/09_aqi.log`): AQI giờ thực đo 2018–2022, Hình 7, ma trận nhầm lẫn giờ (Hình 10), tỷ lệ mức theo tháng (Hình 11), kiểm tra tháng 1 và 12/2022, AQI ngày.

**File tạo ra/sửa:** `src/aqi.py`, `src/09_aqi.py`, `tests/test_aqi.py`; `results/tables/aqi_level_counts.csv`, `aqi_hourly_confusion_tn*.csv`, `aqi_daily_agreement_tn*.csv`, `aqi_monthly_levels_tn*.csv`, `aqi_hourly_tn*.csv`, `aqi_month_hour_mean.csv`; `results/figures/fig7_aqi_month_hour.png`, `fig10_aqi_confusion_tn1.png`, `fig10_aqi_confusion_tn2.png`, `fig11_aqi_monthly_tn1.png`, `fig11_aqi_monthly_tn2.png`

**Kết quả chính** (nguồn: `src/09_aqi.py`):
- Hình 7: tháng 1, AQI giờ cao nhất lúc 10h (91,9), 9h 91,5, 11h 89,7; TB 7–11h = 87,2, TB 16–23h = 62,0. Đỉnh nồng độ tháng 1 lúc 9h → đỉnh AQI (Nowcast) trễ 1 giờ. Không tái lập được đỉnh 16–23h của Hình 7 trong bài.
- Khớp mức theo giờ (TN1, 8.297 giờ): Tốt 95,8% (5.847 giờ); TB 80,3% (2.106); Kém 57,6% (302); Xấu 50,0% (42, < 50 giờ). Khớp tổng thể 90,2%; dự báo thấp hơn 6,6%, cao hơn 3,2%.
- Khớp mức theo giờ (TN2, 7.084 giờ): Tốt 94,8% (4.826); TB 71,7% (1.951); Kém 61,7% (277); Xấu 40,0% (30, < 50 giờ). Khớp tổng thể 86,9%; thấp hơn 8,8%, cao hơn 4,3%.
- Không có giờ Rất xấu / Nguy hại ở cả hai năm.
- Bài: Tốt ~96%, TB ~80%, Kém ~55%, Xấu 63% (TN1) / 28% (TN2).
- Tháng 1/2022: "Kém" thực đo 13,1% (97 giờ), dự báo 12,0% (89 giờ). Tháng 12/2022: thực đo 13,1% (72 giờ), dự báo 11,3% (62 giờ) → **không xác nhận** nhận định "TN2 đánh giá quá cao mức Kém" của bài.
- AQI ngày: TN1 343 ngày, khớp 97,4% (Tốt 232/234; TB 101/105; Kém 1/3; Xấu 0/1). TN2 289 ngày (bỏ 76), khớp 93,4% (Tốt 188/189; TB 81/95; Kém 1/5).

**Vấn đề / chưa xong:**
- Mức Xấu chỉ có 42 / 30 giờ, Kém ngày chỉ 3 / 5 ngày → tỷ lệ khớp ở các mức này không ổn định.
- Sai lệch nghiêng về mức thấp hơn (bỏ sót giờ ô nhiễm), giống bài: 42% giờ Kém (TN1) và 50–60% giờ Xấu bị dự báo xuống một mức.

**Trạng thái duyệt:** Đã duyệt (22/12/2026).

## Giai đoạn 10. Độ ổn định, báo cáo, notebook (22/12/2026)

**Đã làm:**
- Huấn luyện CNN+Bi-LSTM TN1 với seed 7 và 123: `python src/07_deep.py --models CNN+Bi-LSTM --exp tn1 --seed <s> --tag _seed<s>` (log `logs/10_seed7.log`, `logs/10_seed123.log`).
- Viết và chạy `python src/10_stability.py` (log `logs/10_stability.log`).
- Thêm cờ `--skip-train` vào `src/07_deep.py`.
- Viết `REPORT.md`.
- Cài nbformat, nbclient, ipykernel; cập nhật `requirements.txt` (85 gói); viết `src/make_notebook.py`; chạy `python src/make_notebook.py --execute` (log `logs/10_notebook.log`): notebook chạy từ đầu đến cuối, 11 ô code, 0 lỗi.

**File tạo ra/sửa:** `src/10_stability.py`, `src/make_notebook.py`, `src/07_deep.py` (sửa), `models/cnn_bi-lstm_tn1_seed7.keras`, `models/cnn_bi-lstm_tn1_seed123.keras`, `results/tables/metrics_deep_seed7.csv`, `metrics_deep_seed123.csv`, `history_cnn_bi-lstm_tn1_seed*.csv`, `seed_stability.csv`, `results/figures/fig_loss_tn1_seed*.png`, `REPORT.md`, `pm25_hcmc_reproduction.ipynb`, `requirements.txt`

**Kết quả chính** (nguồn: `src/10_stability.py`, `logs/10_notebook.log`):
- CNN+Bi-LSTM TN1: seed 42 R² 0,709 / RMSE 7,96; seed 7 R² 0,702 / RMSE 8,06; seed 123 R² 0,683 / RMSE 8,30. TB R² 0,698 ± 0,013; RMSE 8,11 ± 0,18; khoảng RMSE 0,344, khoảng R² 0,026.
- Khoảng RMSE giữa 5 mô hình (trừ ARIMA) ở TN1: 0,114; TN2: 0,066 → nhỏ hơn dao động theo seed. CNN+Bi-LSTM thấp hơn RMSE của LR (8,013) ở 1/3 seed.
- Notebook: mô hình nạp lại cho đúng chỉ số đã ghi (8/8 "khớp: True"); ARIMA, LR, RF, số giờ hợp lệ, ngày xấu chạy lại cho cùng số; 8/8 test đơn vị OK.

**Vấn đề / chưa xong:**
- Chưa đo dao động theo seed cho LSTM, Bi-LSTM và cho TN2.
- Chưa huấn luyện mô hình trên bản dữ liệu lọc Hampel (chỉ có dữ liệu để phân tích độ nhạy).

**Trạng thái duyệt:** Chờ duyệt (checkpoint cuối)
