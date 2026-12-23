# Báo cáo: dự báo PM2.5 theo giờ ở TP.HCM

**Bài toán:** dự báo nồng độ PM2.5 của giờ kế tiếp từ 24 giờ trước đó (chuỗi đơn biến), so sánh 6 mô hình (ARIMA, LR, RF, LSTM, Bi-LSTM, CNN+Bi-LSTM) trong 2 thí nghiệm, rồi dùng nồng độ dự báo để tính chỉ số chất lượng không khí Việt Nam (VN_AQI).

| | Huấn luyện | Kiểm tra |
|---|---|---|
| TN1 | 01/01/2018 – 31/12/2020 | năm 2021 |
| TN2 | 01/01/2018 – 31/12/2021 | năm 2022 |

Mọi con số trong báo cáo do các script trong `src/` in ra; nguồn ghi trong ngoặc. Nhật ký từng bước ở `PROGRESS.md`, các quyết định ở `DECISIONS.md`. Chạy lại toàn bộ bằng notebook `pm25_hcmc_reproduction.ipynb`.

---

## 1. Mục tiêu

1. Xác định mô hình dự báo PM2.5 theo giờ tốt nhất, và đánh giá chênh lệch giữa các mô hình có ý nghĩa hay không.
2. Đánh giá nồng độ dự báo có đủ tốt để xác định mức VN_AQI theo giờ và theo ngày không, nhất là ở các mức Kém và Xấu.

Để trả lời chặt chẽ, dự án thêm ba phép kiểm tra: so sánh với mốc "giờ sau = giờ trước", đo độ dao động theo seed khởi tạo, và phân tích riêng sai số ở các giờ ô nhiễm cao.

## 2. Dữ liệu

- **Nguồn:** số liệu PM2.5 theo giờ của trạm Đại sứ quán Mỹ tại TP.HCM, bản lưu định dạng AirNow trên GitHub (`dolekhanhdang/Air-Quality-Data-from-U.S.-Embassies`), file YTD 2017–2022. Trang AirNow gốc đã gỡ dữ liệu từ 03/2025.
- **Giá trị hợp lệ:** `Raw Conc.` khi `QC Name = "Valid"` và nồng độ > 0.
- **Quy mô** (`src/01_download.py`): 43.824 giờ, trong đó 40.822 giờ hợp lệ, **thiếu 6,85%**.
- **Tỷ lệ thiếu theo năm:** 3,29% / 5,88% / 1,49% / 5,26% / **18,34%** (2018 → 2022). Có 10 tháng thiếu trên 10%, nặng nhất là 10/2022 (58,5%) và 11/2022 (71,4%).
- **Ngày xấu** (trên 10 giờ thiếu): 116 ngày, gồm 2018: 7; 2019: 20; 2020: 3; 2021: 18; **2022: 68**.

## 3. Tiền xử lý

- **Lọc ngoại lai** (`src/02_clean.py`): bộ lọc Hampel (cửa sổ 25 giờ, 5×MAD) được thử trước nhưng loại cả nhiều đỉnh ô nhiễm thật, nên dự án dùng ngưỡng tuyệt đối: loại các giờ > 200 µg/m³. Ngưỡng này loại 5 giờ (255; 346; 202; 437; 377). Max theo năm sau lọc: 168 / 196 / 132 / 167 / 147. Kết quả lọc Hampel được giữ lại để phân tích độ nhạy.
- **Ngày xấu** vẫn nằm trong chuỗi để cửa sổ 24 giờ liên tục, nhưng không được dùng làm nhãn khi huấn luyện và khi đánh giá.
- **Điền thiếu:** nội suy tuyến tính theo thời gian.
- **Chuẩn hóa:** MinMaxScaler về [0, 1], fit chỉ trên giai đoạn huấn luyện để tránh rò rỉ thông tin của tập kiểm tra.
- **Cửa sổ trượt:** X = 24 giờ trước, y = giờ hiện tại. Validation cho mô hình học sâu = 10% mẫu cuối của tập huấn luyện, giữ thứ tự thời gian.
- **Kích thước dữ liệu học** (`src/04_prepare.py`):

  | | Train | Validation | Kiểm tra |
  |---|---|---|---|
  | TN1 | 23.004 | 2.556 | 8.328 |
  | TN2 | 30.499 | 3.389 | 7.128 |

![Ngoại lai tháng 11/2019](results/figures/fig_outliers_2019-11.png)

## 4. Mô hình

Thiết kế thí nghiệm (6 mô hình, cửa sổ 24 giờ, hai năm kiểm tra) và siêu tham số dựa theo Nguyen và cộng sự (2024). Những điểm nguồn này không nêu do dự án tự chọn và ghi trong `DECISIONS.md`.

| Mô hình | Cấu hình |
|---|---|
| ARIMA | `auto_arima`, p, q ∈ [1, 5], d = 1, chọn theo AIC, MLE → ARIMA(5,1,1) ở cả hai thí nghiệm. Dự báo từng giờ với tham số cố định, cập nhật giá trị thực đo sau mỗi giờ |
| LR | `LinearRegression(fit_intercept=True)` trên 24 độ trễ |
| RF | 100 cây, `max_depth = 9`, `max_features = 1.0` |
| LSTM | LSTM 64 → Dropout 0,2 → Dense 1 (16.961 tham số) |
| Bi-LSTM | Bi-LSTM 128 → Dropout 0,2 → Bi-LSTM 64 → Dropout 0,2 → Dense 1 (297.601 tham số) |
| CNN+Bi-LSTM | Conv1D 256 (kernel 1, relu) → Bi-LSTM 128 mỗi chiều → GlobalAveragePooling1D → Dropout 0,2 → Dense 64 → Dense 32 → Dense 1 (413.313 tham số) |
| Huấn luyện học sâu | Adam, loss MAE, batch 64, tối đa 30 epoch, early stopping 5 (khôi phục trọng số tốt nhất), seed 42 |
| Mốc so sánh | ŷₜ = yₜ₋₁ ("giờ sau = giờ trước") |

## 5. Thống kê mô tả

Nguồn: `src/03_describe.py`, `results/tables/table2_descriptive.csv`. Tính trên chuỗi đã lọc ngoại lai, trước khi điền thiếu. Mỗi ô ghi Mean / SD / Median / Min / Max (µg/m³).

| Năm | Trung bình 24 giờ | Theo giờ |
|---|---|---|
| 2018 | 26,30 / 12,04 / 23,46 / 4,27 / 68,08 | 26,44 / 17,55 / 22 / 1 / 168 |
| 2019 | 26,37 / 13,67 / 22,75 / 3,25 / 92,62 | 25,75 / 16,90 / 21 / 1 / 196 |
| 2020 | 23,00 / 9,40 / 21,06 / 1,56 / 63,58 | 23,12 / 13,96 / 19 / 1 / 132 |
| 2021 | 22,05 / 10,77 / 19,85 / 6,62 / 87,42 | 22,11 / 14,75 / 19 / 1 / 167 |
| 2022 | 23,82 / 10,94 / 20,75 / 8,42 / 125,00 | 23,53 / 14,35 / 20 / 1 / 147 |
| 2018–2022 | 24,32 / 11,59 / 21,67 / 1,56 / 125,00 | 24,21 / 15,68 / 20 / 1 / 196 |

- **Kruskal–Wallis** trên trung bình 24 giờ giữa 5 năm: H = 36,47, **p = 2,3·10⁻⁷**. Nồng độ khác nhau có ý nghĩa giữa các năm; trung vị giảm dần từ 23,5 (2018) xuống 19,9 (2021).
- **Mùa:** tháng 1 cao nhất (35,7), tháng 8 thấp nhất (17,9).
- **Trong ngày:** thấp nhất lúc 1h (20,5), đỉnh lúc **8h** (31,1). Riêng tháng 1 đỉnh lúc 9h (51,4).
- **Tháng 7–9/2021** (giãn cách COVID-19): trung bình **12,67 µg/m³**. Các năm khác cùng kỳ dao động 18,5–22,0.

![Hình 5](results/figures/fig5_monthly_mean.png)
![Hình 6](results/figures/fig6_month_hour.png)

## 6. Kết quả dự báo

Nguồn: `src/08_evaluate.py`, `results/tables/metrics_table.csv`. Chỉ số tính trên µg/m³, chỉ các giờ không thuộc ngày xấu (TN1: 8.328 giờ; TN2: 7.128 giờ). Mỗi ô ghi R² / MAE / RMSE / MAPE.

| Mô hình | TN1 (kiểm tra 2021) | TN2 (kiểm tra 2022) |
|---|---|---|
| ARIMA(5,1,1) | 0,702 / 5,56 / 8,05 / 34,7% | 0,610 / 6,08 / 8,94 / 34,8% |
| LR | 0,705 / 5,56 / 8,01 / 35,8% | **0,618** / 6,03 / **8,86** / 34,6% |
| RF | 0,700 / 5,56 / 8,07 / 36,2% | 0,615 / 5,99 / 8,89 / 34,5% |
| LSTM | 0,707 / 5,45 / 7,99 / 33,4% | 0,612 / 5,98 / 8,92 / 32,7% |
| Bi-LSTM | 0,707 / 5,52 / 7,99 / 35,9% | 0,615 / 5,95 / 8,89 / 32,8% |
| CNN+Bi-LSTM | **0,709** / 5,49 / **7,96** / 35,8% | 0,615 / 5,98 / 8,89 / 32,9% |
| *Giờ trước (mốc)* | *0,656 / 5,89 / 8,65 / 35,8%* | *0,541 / 6,51 / 9,71 / 36,5%* |

- **TN1:** CNN+Bi-LSTM có RMSE thấp nhất, tiếp theo là Bi-LSTM, LSTM và LR. **TN2:** LR có RMSE thấp nhất. Mọi mô hình đều vượt mốc "giờ trước".
- **TN2 phụ thuộc tập giờ đánh giá** (`results/tables/metrics_eval_set_sensitivity.csv`): với LR, nếu tính trên cả 8.760 giờ của năm 2022 (gồm giờ đã nội suy), MAE giảm còn 5,16, MSE 66,8, MAPE 29,0% và R² tăng lên 0,687, vì các giờ nội suy trơn hơn và dễ dự báo hơn giờ thực đo.

![Hình 8](results/figures/fig8_scatter.png)
![Hình 9](results/figures/fig9_daily_2021.png)

**Quá trình huấn luyện học sâu** (`results/tables/metrics_deep.csv`, seed 42, CPU):

| Mô hình | TN | Epoch chạy | Epoch tốt nhất | Thời gian (phút) |
|---|---|---|---|---|
| LSTM | TN1 | 19 | 14 | 0,49 |
| Bi-LSTM | TN1 | 9 | 4 | 1,20 |
| CNN+Bi-LSTM | TN1 | 20 | 15 | 3,08 |
| LSTM | TN2 | 9 | 4 | 1,39 |
| Bi-LSTM | TN2 | 10 | 5 | 6,09 |
| CNN+Bi-LSTM | TN2 | 12 | 7 | 4,35 |

Để so sánh: LR huấn luyện trong 0,01 giây, RF trong 0,9–1,1 giây.

**Sai số ở các giờ ô nhiễm cao** (thực đo > 50 µg/m³; TN1 400 giờ, TN2 367 giờ; nguồn `results/tables/metrics_high_pm.csv`):
- **Mọi mô hình đều đoán thấp.** Sai số có dấu từ −11,9 đến −15,1 µg/m³, và 75–89% số giờ bị đoán thấp hơn thực tế. MAE ở các giờ này là 15,3–17,6.
- Mốc "giờ trước" có MAE 14,0 (TN1) và 15,9 (TN2), thấp hơn mọi mô hình; sai số có dấu chỉ khoảng −7,5 đến −7,9. Các mô hình kéo dự báo về gần mức trung bình, nên càng sai ở chính những giờ cần cảnh báo.

**MAPE theo tháng năm 2021** (`results/tables/metrics_monthly_2021.csv`):
- Với CNN+Bi-LSTM, MAPE tháng 7–9 là 50,7%, các tháng khác là 30,4%. Ba tháng này chiếm 26,5% số giờ nhưng 37,6% tổng sai số tương đối.
- MAE của tháng 7–9 lại thấp nhất năm (3,9–4,6). MAPE cao vì nồng độ thấp (trung bình 11,5–13,6), nên cùng một sai số tuyệt đối thành sai số phần trăm lớn.

## 7. Độ ổn định theo seed

Nguồn: `src/10_stability.py`, `results/tables/seed_stability.csv`. Mô hình CNN+Bi-LSTM, TN1.

| Seed | Số epoch chạy | R² | MAE | RMSE |
|---|---|---|---|---|
| 42 | 20 | 0,709 | 5,49 | 7,96 |
| 7 | 15 | 0,702 | 5,54 | 8,06 |
| 123 | 13 | 0,683 | 5,65 | 8,30 |
| TB ± độ lệch chuẩn | | 0,698 ± 0,013 | 5,56 ± 0,08 | 8,11 ± 0,18 |

- RMSE dao động **0,34** chỉ vì đổi seed. Con số này gấp 3 lần khoảng chênh RMSE giữa 5 mô hình LR, RF, LSTM, Bi-LSTM và CNN+Bi-LSTM ở TN1 (**0,11**).
- R² dao động 0,026 theo seed, trong khi 6 mô hình chỉ chênh nhau 0,008.
- Chỉ 1/3 seed cho CNN+Bi-LSTM tốt hơn LR (RMSE 8,01), và LR là mô hình tất định.

## 8. VN_AQI

Hàm Nowcast và VN_AQI được viết theo QĐ 1459/QĐ-TCMT; bảng ngưỡng PM2.5 đã đối chiếu với văn bản gốc. AQI ngày dùng cùng bảng ngưỡng, khung ngày 01:00 → 00:00 hôm sau. Có 8 test đơn vị, gồm cả ví dụ mẫu Nowcast = 20,3 của Quyết định; cả 8 đều qua (`tests/test_aqi.py`). AQI giờ từ dự báo dùng Nowcast trên chuỗi dự báo thuần. Kết quả dưới đây là của CNN+Bi-LSTM (`src/09_aqi.py`).

**Tỷ lệ khớp mức AQI theo giờ** (chuẩn hóa theo mức thực đo; trong ngoặc là số giờ thực đo):

| Mức | TN1 | TN2 |
|---|---|---|
| Tốt | 95,8% (5.847) | 94,8% (4.826) |
| Trung bình | 80,3% (2.106) | 71,7% (1.951) |
| Kém | 57,6% (302) | 61,7% (277) |
| Xấu | 50,0% (42)* | 40,0% (30)* |
| Khớp tổng thể | 90,2% | 86,9% |

\* Dưới 50 giờ, nên tỷ lệ khớp không ổn định. Không có giờ Rất xấu hay Nguy hại.

- **Lệch về mức thấp hơn.** Tỷ lệ giờ bị dự báo thấp hơn mức thật (6,6% và 8,8%) gấp đôi tỷ lệ bị dự báo cao hơn (3,2% và 4,3%). Có 37–42% giờ Kém và 50–60% giờ Xấu bị dự báo tụt xuống một mức.
- **Theo tháng năm 2022 (TN2):** tỷ lệ giờ Kém thực đo so với dự báo là 13,1% / 12,0% ở tháng 1 và 13,1% / 11,3% ở tháng 12.
- **AQI ngày** (đủ 24 giờ):
  - TN1: 343 ngày, khớp 97,4% (Tốt 232/234; Trung bình 101/105; Kém 1/3; Xấu 0/1).
  - TN2: 289 ngày, khớp 93,4% (Tốt 188/189; Trung bình 81/95; Kém 1/5).
- **AQI theo tháng × giờ:** AQI tháng 1 cao nhất lúc **10h (91,9)**; trung bình khung 7–11h là 87,2, khung 16–23h là 62,0.

![Hình 7](results/figures/fig7_aqi_month_hour.png)
![Hình 10 – TN1](results/figures/fig10_aqi_confusion_tn1.png)
![Hình 10 – TN2](results/figures/fig10_aqi_confusion_tn2.png)
![Hình 11 – TN2](results/figures/fig11_aqi_monthly_tn2.png)

## 9. Trả lời hai mục tiêu

**(1) Mô hình nào dự báo PM2.5 theo giờ tốt nhất?**

Không có mô hình nào tốt hơn rõ rệt.
- Với seed 42, CNN+Bi-LSTM có RMSE thấp nhất ở TN1 (7,96), còn LR thấp nhất ở TN2 (8,86).
- Tuy vậy, 5 mô hình (trừ ARIMA) chỉ chênh nhau 0,11 RMSE ở TN1 và 0,07 ở TN2, nhỏ hơn nhiều so với dao động 0,34 khi chỉ đổi seed của CNN+Bi-LSTM.
- Hồi quy tuyến tính trên 24 lag, vốn tất định và huấn luyện dưới 1 giây, cho kết quả tương đương các mạng học sâu.

So với mốc "giờ sau = giờ trước", các mô hình chỉ giảm RMSE 6,7–8,7%, tăng R² 0,045–0,077, và giảm MAE 5,6–8,6%. Phần lớn khả năng dự báo đến từ tính liên tục của chuỗi: hệ số lớn nhất của LR nằm ở lag t−1 (0,66).

**(2) Nồng độ dự báo có đủ tốt để xác định mức VN_AQI không?**
- **Đủ tốt ở các mức thường gặp.** Mức Tốt khớp khoảng 95%, mức Trung bình 72–80% theo giờ. Theo ngày, mức khớp tổng thể là 93–97%.
- **Chưa đủ ở các mức cần cảnh báo.** Mức Kém chỉ khớp 58–62% theo giờ, mức Xấu 40–50% (và chỉ có 30–42 giờ để đánh giá). Lỗi nghiêng về phía báo thấp hơn mức thật.
- Ở các giờ trên 50 µg/m³, mô hình đoán thấp trung bình 12–15 µg/m³, còn kém hơn cả mốc "giờ trước".
- Số ngày Kém và Xấu quá ít (1–5 ngày) nên không đánh giá được AQI ngày ở các mức này.

## 10. Hạn chế

- **Giãn cách COVID-19 năm 2021.** Tháng 7–9/2021 có nồng độ thấp bất thường (12,7 µg/m³). Hệ quả:
  - Năm kiểm tra của TN1 không đại diện cho năm bình thường.
  - MAPE của TN1 bị đẩy lên, vì tháng 7–9 chiếm 37,6% tổng sai số tương đối.
  - Tập validation của TN2 (25/07–31/12/2021) chứa trọn giai đoạn này, có thể làm early stopping lệch.
- **Dữ liệu 2022 thiếu nặng** (18,3%, 68 ngày xấu), nên kết quả TN2 phụ thuộc vào cách chọn giờ đánh giá.
- **Ngưỡng ngoại lai 200 µg/m³ là lựa chọn chủ quan.** Bộ lọc Hampel đã được chạy lại để so sánh độ nhạy (`data/processed/pm25_hourly_clean_hampel.csv`), nhưng chưa huấn luyện lại mô hình trên dữ liệu này.
- **Chỉ 3 seed và chỉ cho một mô hình** (CNN+Bi-LSTM ở TN1). Chưa đo độ dao động theo seed của LSTM và Bi-LSTM.
- **TensorFlow chạy trên CPU** (oneDNN). Huấn luyện lại cùng seed có thể cho số hơi khác do sai số dấu phẩy động; notebook vì vậy mặc định nạp mô hình đã lưu.
- **Chuỗi đơn biến.** Không dùng khí tượng, nên khó bắt các đợt tăng đột ngột, đúng ở những giờ quan trọng cho cảnh báo.

## 11. Chạy lại

```
py -3.12 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python src\make_notebook.py --execute   # chạy toàn bộ, nạp mô hình học sâu đã lưu
```

Hoặc chạy lần lượt các script `src/01_download.py` → `src/10_stability.py`. Đặt `SKIP_TRAIN = False` trong notebook để huấn luyện lại (khoảng 25 phút trên CPU).

## Tài liệu tham khảo

- Nguyen, T. N. T., Trinh, T. D., Vu, P. C. L. T., & Bao, P. T. (2024). *Statistical and machine learning approaches for estimating pollution of fine particulate matter (PM2.5) in Vietnam.* Journal of Environmental Engineering and Landscape Management, 32(4), 292–304. https://doi.org/10.3846/jeelm.2024.22361
- Tổng cục Môi trường (2019). Quyết định số 1459/QĐ-TCMT về việc ban hành Hướng dẫn kỹ thuật tính toán và công bố chỉ số chất lượng không khí Việt Nam (VN_AQI).
