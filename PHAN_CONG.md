# Phân công học code và trình bày dự án PM2.5 TP.HCM

Mục đích: 4 thành viên mỗi người nắm chắc một phần của dự án, đủ để trình bày bằng slide, mở code ra giải thích và trả lời câu hỏi của giảng viên. Ai cũng phải hiểu **phần chung** ở mục 1; phần riêng chia theo thứ tự trình bày của slide.

| Người | Phần phụ trách | Slide trình bày | Code chính |
|---|---|---|---|
| **Người 1** | Bài toán, dữ liệu, làm sạch | 1–5: Bìa, Bài toán, Quy trình, Dữ liệu, Ngoại lai | `01_download.py`, `02_clean.py` |
| **Người 2** | Mô tả dữ liệu, chuẩn bị dữ liệu học, ARIMA, LR, RF | 6–7: Mô tả, Mô hình (phần thống kê và học máy) | `03_describe.py`, `04_prepare.py`, `05_arima.py`, `06_lr_rf.py` |
| **Người 3** | Học sâu, đánh giá, độ ổn định theo seed | 7–10: Mô hình (phần học sâu), Kết quả, Seed, Mốc | `07_deep.py`, `08_evaluate.py`, `10_stability.py`, `common.py` |
| **Người 4** | Giờ ô nhiễm cao, VN_AQI, kết luận | 11–15: Giờ cao, VN_AQI, Kết luận, Hạn chế, Cảm ơn | `aqi.py`, `09_aqi.py`, `tests/test_aqi.py`, notebook |

Khối lượng gần bằng nhau: Người 1 ít code mô hình nhưng phải mở đầu và giới thiệu cả quy trình; Người 4 ít slide kỹ thuật nhưng phải tự giải thích công thức VN_AQI và trả lời câu hỏi tổng kết.

---

## 1. Phần chung (cả 4 người đều phải nắm)

### 1.1. Bài toán trong 3 câu
- Dự báo nồng độ PM2.5 **của giờ kế tiếp** từ **24 giờ trước đó**, chỉ dùng chính chuỗi PM2.5 (đơn biến), dữ liệu trạm Đại sứ quán Mỹ tại TP.HCM, 2018–2022.
- So sánh 6 mô hình: ARIMA, LR, RF, LSTM, Bi-LSTM, CNN+Bi-LSTM, cộng một mốc đơn giản "giờ sau = giờ trước".
- Dùng nồng độ dự báo để tính VN_AQI theo Quyết định 1459/QĐ-TCMT, xem có xác định đúng mức chất lượng không khí không.

### 1.2. Hai thí nghiệm

| | Huấn luyện | Kiểm tra |
|---|---|---|
| TN1 | 01/01/2018 – 31/12/2020 | năm 2021 |
| TN2 | 01/01/2018 – 31/12/2021 | năm 2022 |

### 1.3. Quy trình 11 giai đoạn
`00_check_env` → `01_download` → `02_clean` → `03_describe` → `04_prepare` → `05_arima` → `06_lr_rf` → `07_deep` → `08_evaluate` → `09_aqi` → `10_stability`. Mỗi script đọc file của bước trước trong `data/processed/` và ghi kết quả vào `results/tables/`, `results/figures/`, `models/`.

### 1.4. Năm con số ai cũng phải thuộc
- 43.824 giờ, thiếu **6,85%**; năm 2022 thiếu **18,34%**.
- TN1: CNN+Bi-LSTM tốt nhất, RMSE **7,96**; TN2: LR tốt nhất, RMSE **8,86**.
- 5 mô hình chênh nhau chỉ **0,11** RMSE (TN1), trong khi đổi seed làm RMSE của CNN+Bi-LSTM dao động **0,34**.
- Các mô hình chỉ giảm RMSE **6,7–8,7%** so với mốc "giờ trước".
- VN_AQI: mức Tốt khớp ~95%, Kém chỉ 58–62%, Xấu 40–50%; lỗi nghiêng về **báo thấp**.

### 1.5. Kết luận chính (ai bị hỏi cũng trả lời được)
1. Không có mô hình nào tốt hơn rõ rệt; hồi quy tuyến tính (huấn luyện 0,01 giây) ngang các mạng học sâu.
2. Dự báo đủ tốt ở mức thường gặp, chưa đủ tin cậy để cảnh báo ở mức Kém, Xấu.

### 1.6. Tài liệu cần đọc
- `REPORT.md`: toàn bộ kết quả. Mỗi người đọc kỹ mục của mình, đọc lướt phần còn lại.
- `DECISIONS.md`: lý do của mọi lựa chọn. Rất hay bị hỏi "tại sao làm vậy".
- `PROGRESS.md`: nhật ký từng giai đoạn, có các con số do code in ra.
- Thiết kế thí nghiệm dựa theo Nguyen và cộng sự (2024), JEELM 32(4): 292–304. Nếu giảng viên hỏi nguồn, nêu bài này.

### 1.7. Cách chạy lại (mỗi người tự chạy được trên máy mình)
```
py -3.12 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python src\make_notebook.py --execute
```
Notebook nạp mô hình học sâu đã lưu nên không phải huấn luyện lại. Chạy riêng một bước: `.venv\Scripts\python src\04_prepare.py`.

---

## 2. Người 1: Bài toán, dữ liệu, làm sạch

### 2.1. Code cần đọc
| File | Hàm | Làm gì |
|---|---|---|
| `src/00_check_env.py` | | In phiên bản Python, thư viện, CPU/GPU |
| `src/01_download.py` | `download` | Tải 6 file YTD 2017–2022 từ GitHub vào `data/raw/` |
| | `load_and_merge` | Ghép file, đọc cột `Date (LT)` dạng `%Y-%m-%d %I:%M %p`, bỏ dòng trùng |
| | `to_hourly` | Giữ `Raw Conc.` khi `QC Name == "Valid"` và > 0, còn lại NaN; `asfreq("h")` để đủ mọi giờ |
| | `report` | In số giờ hợp lệ, tỷ lệ thiếu theo năm và tháng |
| `src/02_clean.py` | `ABS_THRESHOLD = 200` | Loại giờ > 200 µg/m³ (phương án chính) |
| | `hampel_mask` | Bộ lọc Hampel: trung vị trượt 25 giờ, MAD × 1,4826, ngoại lai khi lệch > 5×MAD |
| | `spike_mask` | Quy tắc đỉnh đơn, chỉ dùng trong phương án Hampel |
| | `main` | Đánh dấu ngày xấu (> 10 giờ thiếu), nội suy theo thời gian, lưu `pm25_hourly_clean.csv` |

### 2.2. Kiến thức cần học
- **Chuỗi thời gian theo giờ trong pandas:** `DatetimeIndex`, `asfreq("h")` (tạo đủ các giờ, giờ không có dòng thành NaN), `resample`, `groupby(index.year)`.
- **Vì sao file 2017 cũng tải:** mỗi file YTD bắt đầu từ 01:00 ngày 1/1; giờ 00:00 ngày 01/01/2018 nằm ở dòng cuối file 2017.
- **Kiểm soát chất lượng (QC):** vì sao bỏ giá trị không "Valid", vì sao coi 0 là thiếu (nồng độ PM2.5 bằng 0 không có thật ở đô thị).
- **Ngoại lai:**
  - Ngưỡng tuyệt đối: đơn giản, loại đúng 5 giờ (255; 346; 202; 437; 377).
  - Bộ lọc Hampel: trung vị trượt, MAD (độ lệch tuyệt đối trung vị), hệ số 1,4826 để MAD tương đương độ lệch chuẩn khi dữ liệu chuẩn. Nhược điểm: loại cả đỉnh ô nhiễm thật trong mùa khô.
- **Nội suy tuyến tính theo thời gian** (`interpolate(method="time")`) và hạn chế của nó khi thiếu cả chuỗi dài (tháng 11/2022 thiếu 71,4%).
- **Ngày xấu:** vì sao giữ trong chuỗi (để cửa sổ 24 giờ liên tục) nhưng không dùng làm nhãn khi huấn luyện và đánh giá.

### 2.3. Con số phải thuộc
- 43.824 giờ; 40.822 giờ hợp lệ; thiếu 6,85%.
- Thiếu theo năm 2018 → 2022: 3,29% / 5,88% / 1,49% / 5,26% / 18,34%. 10 tháng thiếu trên 10%; nặng nhất 10/2022 (58,5%) và 11/2022 (71,4%).
- 116 ngày xấu, riêng 2022 có 68 ngày.
- Max theo năm sau lọc: 168 / 196 / 132 / 167 / 147.

### 2.4. Câu hỏi giảng viên có thể hỏi
- *Tại sao không dùng Hampel?* Hampel loại cả đỉnh thật; ngưỡng 200 chỉ loại 5 giờ đều là đỉnh cô lập (ví dụ 437 và 377 ngày 08/11/2019, cao gấp 3–4 lần giờ liền kề). Ngưỡng 200 là lựa chọn chủ quan, đã nêu trong hạn chế; kết quả Hampel vẫn lưu để so sánh (`--method hampel`).
- *Nội suy có làm sai kết quả không?* Giờ nội suy chỉ làm đầu vào; giờ thuộc ngày xấu không được dùng làm đích khi đánh giá.
- *Dữ liệu lấy ở đâu khi AirNow đã gỡ?* Bản lưu trên GitHub, giữ nguyên định dạng gốc AirNow.

### 2.5. Bài tự kiểm
- Chạy `src\01_download.py` và `src\02_clean.py`, tìm trong kết quả in ra các con số ở mục 2.3.
- Mở `results/figures/fig_outliers_2019-11.png`, giải thích được hình.
- Chạy `src\02_clean.py --method hampel --out thu_hampel.csv`, so số giờ bị loại với phương án ngưỡng (xóa file thử sau đó).

---

## 3. Người 2: Mô tả dữ liệu, chuẩn bị dữ liệu học, ARIMA, LR, RF

### 3.1. Code cần đọc
| File | Hàm | Làm gì |
|---|---|---|
| `src/03_describe.py` | `describe`, `table2` | Mean, SD, median, min, max theo năm, cho số liệu giờ và trung bình 24 giờ |
| | `main` | Kruskal–Wallis, hình tháng (Hình 5), bản đồ nhiệt tháng × giờ (Hình 6) |
| `src/04_prepare.py` | `make_windows` | Tạo cửa sổ trượt bằng `sliding_window_view`: X = 24 giờ trước, y = giờ hiện tại |
| | `build` | Fit MinMaxScaler **chỉ trên giai đoạn huấn luyện**, chia train / val (10% cuối) / test, bỏ mẫu ngày xấu, lưu `supervised_tn1.npz`, `supervised_tn2.npz`; có `assert` kiểm tra không rò rỉ |
| `src/05_arima.py` | `run` | `pm.auto_arima` chọn bậc theo AIC; `statsmodels ARIMA(...).fit()`, rồi `.append(test, refit=False)` và `predict` từng bước 1 giờ |
| `src/06_lr_rf.py` | `build_models` | `LinearRegression`, `RandomForestRegressor(n_estimators=100, max_depth=9, max_features=1.0)` |
| | `main` | Huấn luyện, dự báo trên dữ liệu chuẩn hóa, đảo chuẩn hóa rồi tính chỉ số |

### 3.2. Kiến thức cần học
- **Thống kê mô tả và kiểm định Kruskal–Wallis:** kiểm định phi tham số so sánh nhiều nhóm theo hạng; dùng khi dữ liệu không chuẩn. Đọc được H và p.
- **Chuỗi thời gian thành bài toán học có giám sát:** cửa sổ trượt, vì sao cửa sổ đầu tiên của năm kiểm tra được dùng giờ cuối năm trước.
- **Rò rỉ dữ liệu (data leakage):** vì sao scaler chỉ fit trên tập huấn luyện; vì sao validation lấy 10% **cuối** và không xáo trộn.
- **ARIMA(p, d, q):** AR, sai phân, MA; AIC; auto_arima stepwise. Phân biệt dự báo 1 bước có cập nhật thực đo (cách dự án làm) với dự báo cả năm một lần (rất kém).
- **Hồi quy tuyến tính trên 24 độ trễ:** đọc `coef_`; hệ số lớn nhất ở lag t−1 (0,66), cho thấy chuỗi có tính liên tục mạnh.
- **Random Forest:** bagging, `max_depth`, `max_features=1.0` (mỗi lần chia xét cả 24 đặc trưng).
- **Đảo chuẩn hóa** (`inverse_scale` trong `common.py`) trước khi tính chỉ số.

### 3.3. Con số phải thuộc
- Trung vị trung bình ngày giảm từ 23,5 (2018) xuống 19,9 µg/m³ (2021). Kruskal–Wallis H = 36,47, p = 2,3·10⁻⁷.
- Tháng 1 cao nhất (35,7), tháng 8 thấp nhất (17,9). Trong ngày: thấp nhất 1h (20,5), đỉnh 8h (31,1); tháng 1 đỉnh 9h.
- Tháng 7–9/2021 (giãn cách): 12,67 µg/m³, các năm khác cùng kỳ 18,5–22,0.
- Kích thước: TN1 train 23.004 / val 2.556 / test 8.328; TN2 30.499 / 3.389 / 7.128.
- ARIMA chọn được (5,1,1) ở cả hai thí nghiệm; auto_arima mất 75 s (TN1) và 103,5 s (TN2).
- R² / RMSE: ARIMA 0,702 / 8,05 (TN1), 0,610 / 8,94 (TN2); LR 0,705 / 8,01 và 0,618 / 8,86; RF 0,700 / 8,07 và 0,615 / 8,89.
- LR huấn luyện 0,01 giây, RF 0,9–1,1 giây.

### 3.4. Câu hỏi giảng viên có thể hỏi
- *Vì sao không chuẩn hóa trên toàn chuỗi?* Min và max của năm kiểm tra sẽ lọt vào quá trình huấn luyện (rò rỉ).
- *ARIMA có dùng dữ liệu tương lai không?* Không. Tham số cố định sau khi ước lượng trên tập huấn luyện; mỗi giờ chỉ dùng thực đo đến giờ trước.
- *Vì sao LR tốt ngang học sâu?* Quan hệ giữa giờ trước và giờ sau gần tuyến tính; lag t−1 chiếm phần lớn khả năng dự báo.
- *Vì sao các năm khác nhau có ý nghĩa mà vẫn gộp để huấn luyện?* Mô hình học quan hệ ngắn hạn giữa các giờ, không học mức trung bình năm; đây cũng là một nguyên nhân TN2 khó hơn TN1.

### 3.5. Bài tự kiểm
- Chạy `src\04_prepare.py`, đọc 2 mẫu đầu của tập kiểm tra in ra và chỉ ra cửa sổ X bắt đầu và kết thúc ở giờ nào.
- Chạy `src\06_lr_rf.py`, in `coef_` của LR, chỉ ra lag nào có hệ số lớn nhất.
- Đọc `models/arima_tn1_summary.txt`, giải thích các hệ số ar.L1…ar.L5, ma.L1.

---

## 4. Người 3: Học sâu, đánh giá, độ ổn định theo seed

### 4.1. Code cần đọc
| File | Hàm | Làm gì |
|---|---|---|
| `src/common.py` | `set_seed`, `metrics`, `inverse_scale`, `save_predictions` | Cố định seed; 5 chỉ số R², MAE, MSE, RMSE, MAPE; đảo chuẩn hóa; lưu dự báo |
| `src/07_deep.py` | `build_model` | Kiến trúc 3 mô hình |
| | `fit` | Adam, loss MAE, batch 64, tối đa 30 epoch, `EarlyStopping(patience=5, restore_best_weights=True)` |
| | `run_full`, `check_saved` | Huấn luyện đủ, lưu `models/*.keras`, lịch sử loss; `--skip-train` để nạp mô hình đã lưu |
| `src/08_evaluate.py` | `persistence` | Mốc "giờ sau = giờ trước": ŷₜ = yₜ₋₁ |
| | `main` | Bảng chỉ số tổng hợp, Hình 8 (tán xạ), Hình 9 (trung bình ngày 2021), sai số giờ > 50 µg/m³, MAPE theo tháng |
| `src/10_stability.py` | `main` | Tổng hợp CNN+Bi-LSTM ở TN1 với seed 42, 7, 123 |

### 4.2. Kiến thức cần học
- **LSTM:** cổng quên, cổng vào, cổng ra, trạng thái ô; vì sao hợp với chuỗi thời gian.
- **Bi-LSTM:** đọc cửa sổ theo cả hai chiều; `return_sequences=True` khi xếp chồng 2 lớp.
- **CNN+Bi-LSTM:** Conv1D 256 bộ lọc, kernel 1 (biến mỗi giờ thành vector 256 chiều), Bi-LSTM 128 mỗi chiều (đầu ra 256), GlobalAveragePooling1D, rồi Dense 64 → 32 → 1. Đọc được `model.summary()` (`src\07_deep.py --summary`).
- **Huấn luyện:** Adam, loss MAE, Dropout, batch, epoch, early stopping, tập validation; đọc đường cong loss (`fig_loss_tn1.png`, `fig_loss_tn2.png`).
- **Số tham số:** LSTM 16.961, Bi-LSTM 297.601, CNN+Bi-LSTM 413.313. Tự tính được số tham số của lớp LSTM(64) với đầu vào 1 chiều: 4 × (64 × (64 + 1) + 64) = 16.896, cộng Dense 65 = 16.961.
- **Chỉ số đánh giá:** công thức 5 chỉ số; vì sao MAPE cao khi nồng độ thấp.
- **Mốc so sánh** và ý nghĩa: mô hình phải vượt mốc này mới chứng tỏ học được gì.
- **Seed và độ ngẫu nhiên:** khởi tạo trọng số, xáo trộn batch, Dropout; vì sao phải so chênh lệch giữa mô hình với dao động theo seed.

### 4.3. Con số phải thuộc
- Bảng kết quả (R² / RMSE): LSTM 0,707 / 7,99 và 0,612 / 8,92; Bi-LSTM 0,707 / 7,99 và 0,615 / 8,89; CNN+Bi-LSTM 0,709 / 7,96 và 0,615 / 8,89; mốc giờ trước 0,656 / 8,65 và 0,541 / 9,71.
- Đánh giá trên 8.328 giờ (TN1), 7.128 giờ (TN2), bỏ ngày xấu.
- Epoch chạy / tốt nhất: CNN+Bi-LSTM TN1 20 / 15 (3,08 phút); Bi-LSTM TN2 10 / 5 (6,09 phút, lâu nhất).
- So với mốc: RMSE giảm 6,7–8,7%, R² tăng 0,045–0,077, MAE giảm 5,6–8,6%.
- Seed: RMSE 7,96 / 8,06 / 8,30 (seed 42 / 7 / 123), trung bình 8,11 ± 0,18; dao động 0,34, gấp 3 lần khoảng chênh 0,11 giữa 5 mô hình. Chỉ 1/3 seed tốt hơn LR.
- TN2 phụ thuộc tập giờ đánh giá: LR tính cả giờ nội suy năm 2022 thì MAE 5,16, R² 0,687.
- MAPE tháng 7–9/2021 của CNN+Bi-LSTM: 50,7% so với 30,4% các tháng khác.

### 4.4. Câu hỏi giảng viên có thể hỏi
- *Vì sao `shuffle=True` mà vẫn là chuỗi thời gian?* Mỗi mẫu đã là một cửa sổ độc lập; xáo trộn chỉ trong tập huấn luyện, validation và test vẫn đúng thứ tự thời gian.
- *Vì sao học sâu không hơn LR?* Đầu vào chỉ có 24 giá trị của một biến; thông tin chủ yếu nằm ở giờ trước, mô hình phức tạp không có thêm gì để khai thác.
- *Vì sao TN2 kém hơn TN1?* Năm 2022 thiếu nhiều, tập validation của TN2 rơi đúng giai đoạn giãn cách 2021, và các giờ thực đo khó dự báo hơn giờ nội suy.
- *Kết quả có lặp lại được không?* Seed cố định; huấn luyện lại trên CPU có thể lệch nhỏ do số dấu phẩy động nên notebook nạp mô hình đã lưu.

### 4.5. Bài tự kiểm
- Chạy `src\07_deep.py --summary`, đối chiếu kích thước đầu ra từng lớp của CNN+Bi-LSTM: (24, 256) → (24, 256) → (256) → (64) → (32) → (1).
- Chạy `src\07_deep.py --skip-train` và `src\08_evaluate.py`, tìm lại bảng chỉ số ở mục 4.3.
- Mở `results/tables/history_cnn_bi-lstm_tn1.csv`, chỉ ra epoch có val_loss thấp nhất.

---

## 5. Người 4: Giờ ô nhiễm cao, VN_AQI, kết luận

### 5.1. Code cần đọc
| File | Hàm | Làm gì |
|---|---|---|
| `src/aqi.py` | `vn_aqi_pm25` | Nội suy tuyến tính từng đoạn theo bảng ngưỡng (BP 0, 25, 50, 80, 150, 250, 350, 500 ↔ AQI 0, 50, 100, 150, 200, 300, 400, 500), làm tròn |
| | `aqi_level` | Xếp 6 mức: Tốt, Trung bình, Kém, Xấu, Rất xấu, Nguy hại |
| | `nowcast_window`, `nowcast_pm25` | Nowcast 12 giờ có trọng số; chỉ tính khi có ít nhất 2 trong 3 giờ gần nhất |
| | `daily_mean_qd1459` | Trung bình ngày theo QĐ 1459: từ 01:00 đến 00:00 hôm sau |
| `tests/test_aqi.py` | 8 test | Ngưỡng, nội suy tính tay, mức, ví dụ Nowcast = 20,3 của QĐ, giờ thiếu, khung ngày |
| `src/09_aqi.py` | `confusion`, `plot_confusion` | Ma trận khớp mức thực đo × dự báo (Hình 10), AQI theo tháng (Hình 11), AQI ngày |
| `src/08_evaluate.py` | phần giờ > 50 µg/m³ | Bảng `metrics_high_pm.csv` |
| `src/make_notebook.py` | | Tạo và chạy notebook tổng hợp |

### 5.2. Kiến thức cần học
- **VN_AQI theo Quyết định 1459/QĐ-TCMT (2019):** công thức nội suy, bảng ngưỡng PM2.5, 6 mức và màu.
- **Nowcast:** w* = Cmin/Cmax trong 12 giờ, w = max(w*, 0,5), trung bình có trọng số wⁱ⁻¹. Tự tính tay một ví dụ được.
- **AQI giờ và AQI ngày** khác nhau ở đâu (Nowcast và trung bình 24 giờ, cùng bảng ngưỡng).
- **Ma trận nhầm lẫn** chuẩn hóa theo hàng: trục dọc là thực đo, trục ngang là dự báo; đọc tỷ lệ khớp và lệch.
- **Độ tin cậy khi ít mẫu:** mức Xấu chỉ 30–42 giờ, nên tỷ lệ khớp không ổn định.
- **Sai số có dấu** mean(ŷ − y): âm là đoán thấp; vì sao mô hình kéo dự báo về trung bình (loss MAE, đỉnh hiếm).
- **Kiểm thử đơn vị** với `unittest`: chạy `.venv\Scripts\python -m unittest tests.test_aqi -v`.

### 5.3. Con số phải thuộc
- Giờ > 50 µg/m³: 400 giờ (TN1), 367 giờ (TN2). Mọi mô hình đoán thấp −11,9 đến −15,1 µg/m³; 75–89% số giờ bị đoán thấp; MAE 15,3–17,6. Mốc giờ trước có MAE 14,0 / 15,9, tốt hơn mọi mô hình ở các giờ này.
- Tỷ lệ khớp mức AQI giờ (CNN+Bi-LSTM), TN1 / TN2: Tốt 95,8% / 94,8%; Trung bình 80,3% / 71,7%; Kém 57,6% / 61,7%; Xấu 50,0% (42 giờ) / 40,0% (30 giờ). Khớp tổng thể 90,2% / 86,9%.
- Báo thấp hơn mức thật 6,6% / 8,8% số giờ, gấp đôi báo cao hơn (3,2% / 4,3%).
- AQI ngày: TN1 343 ngày, khớp 97,4%; TN2 289 ngày, khớp 93,4%.
- AQI tháng 1 cao nhất lúc 10h (91,9).
- 8/8 test đơn vị qua.

### 5.4. Câu hỏi giảng viên có thể hỏi
- *Vì sao khớp tổng thể 90% mà vẫn nói chưa đủ?* Vì 90% đến chủ yếu từ mức Tốt (chiếm đa số giờ); ở mức cần cảnh báo chỉ khớp 40–62% và lỗi nghiêng về báo thấp, tức bỏ sót giờ ô nhiễm.
- *Ngưỡng AQI lấy từ đâu, đã kiểm tra chưa?* Đã đối chiếu văn bản gốc QĐ 1459/QĐ-TCMT, có test với ví dụ mẫu của Quyết định.
- *Hướng cải thiện?* Thêm biến khí tượng (gió, mưa, độ ẩm) và biến lịch; loss nhấn mạnh giờ ô nhiễm cao; thêm seed cho mọi mô hình.
- *Hạn chế lớn nhất?* Giãn cách COVID-19 làm năm 2021 không đại diện; dữ liệu 2022 thiếu 18,3%; chuỗi đơn biến; ngưỡng ngoại lai chủ quan; chỉ 3 seed cho một mô hình.

### 5.5. Bài tự kiểm
- Tính tay AQI của nồng độ 35 µg/m³: (100 − 50)/(50 − 25) × (35 − 25) + 50 = 70 → mức Trung bình. Kiểm tra bằng `vn_aqi_pm25(35)`.
- Chạy `.venv\Scripts\python -m unittest tests.test_aqi -v`, thấy 8 test qua.
- Mở `results/figures/fig10_aqi_confusion_tn1.png`, đọc được ô Kém → Trung bình nghĩa là gì.

---

## 6. Kế hoạch chuẩn bị

| Buổi | Việc |
|---|---|
| 1 | Cả nhóm đọc mục 1 và `REPORT.md`, cài môi trường, chạy notebook thành công trên máy mỗi người |
| 2 | Mỗi người đọc code và học kiến thức phần mình (mục 2–5), làm bài tự kiểm |
| 3 | Mỗi người giảng lại phần mình cho 3 người còn lại trong 5 phút, kèm mở code; người nghe đặt câu hỏi ở mục "Câu hỏi giảng viên có thể hỏi" |
| 4 | Tập trình bày cả bộ slide theo thứ tự, bấm giờ; đổi chéo: mỗi người trả lời thử 2 câu hỏi của phần người khác |

**Chuyển lượt khi trình bày:** Người 1 kết thúc ở slide Ngoại lai bằng câu "dữ liệu sạch này được đưa vào mô hình như thế nào"; Người 2 kết thúc ở LR, RF; Người 3 kết thúc ở slide Mốc; Người 4 trình bày đến hết và điều phối phần hỏi đáp (chuyển câu hỏi cho đúng người phụ trách).
