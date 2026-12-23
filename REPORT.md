# Báo cáo tái lập: dự báo PM2.5 theo giờ ở TP.HCM

**Bài được tái lập:** Nguyen, T. N. T., Trinh, T. D., Vu, P. C. L. T., & Bao, P. T. (2024). *Statistical and machine learning approaches for estimating pollution of fine particulate matter (PM2.5) in Vietnam.* Journal of Environmental Engineering and Landscape Management, 32(4), 292–304. https://doi.org/10.3846/jeelm.2024.22361

**Bài toán:** dự báo nồng độ PM2.5 của giờ kế tiếp từ 24 giờ trước đó (chuỗi đơn biến), so sánh 6 mô hình (ARIMA, LR, RF, LSTM, Bi-LSTM, CNN+Bi-LSTM) trong 2 thí nghiệm, rồi dùng nồng độ dự báo để tính VN_AQI.

| | Huấn luyện | Kiểm tra |
|---|---|---|
| TN1 | 01/01/2018 – 31/12/2020 | năm 2021 |
| TN2 | 01/01/2018 – 31/12/2021 | năm 2022 |

Mọi con số trong báo cáo do các script trong `src/` in ra; nguồn ghi trong ngoặc. Nhật ký từng bước ở `PROGRESS.md`, các quyết định ở `DECISIONS.md`. Chạy lại toàn bộ bằng notebook `pm25_hcmc_reproduction.ipynb`.

---

## 1. Dữ liệu

- **Nguồn:** số liệu PM2.5 theo giờ của trạm Đại sứ quán Mỹ tại TP.HCM, bản lưu định dạng AirNow trên GitHub (`dolekhanhdang/Air-Quality-Data-from-U.S.-Embassies`), file YTD 2017–2022. Trang AirNow gốc đã gỡ dữ liệu từ 03/2025.
- **Giá trị hợp lệ:** `Raw Conc.` khi `QC Name = "Valid"` và nồng độ > 0.
- **Quy mô** (`src/01_download.py`): 43.824 giờ, trong đó 40.822 giờ hợp lệ, **thiếu 6,85%**. Bài báo ghi khoảng 3%.
- **Tỷ lệ thiếu theo năm:** 3,29% / 5,88% / 1,49% / 5,26% / **18,34%** (2018 → 2022). Có 10 tháng thiếu trên 10%, nặng nhất là 10/2022 (58,5%) và 11/2022 (71,4%).
- **Ngoại lai:** loại 5 giờ có nồng độ > 200 µg/m³ (255; 346; 202; 437; 377). Sau khi loại, max theo năm là 168 / 196 / 132 / 167 / 147, **khớp Bảng 2 của bài cả 5 năm** (`src/02_clean.py`).
- **Ngày xấu** (trên 10 giờ thiếu): 116 ngày, gồm 2018: 7; 2019: 20; 2020: 3; 2021: 18; **2022: 68**. Ngày xấu vẫn nằm trong chuỗi để cửa sổ 24 giờ liên tục, nhưng không được dùng làm nhãn khi huấn luyện và khi đánh giá.
- **Điền thiếu:** nội suy tuyến tính theo thời gian.
- **Kích thước dữ liệu học** (`src/04_prepare.py`):

  | | Train | Validation | Kiểm tra |
  |---|---|---|---|
  | TN1 | 23.004 | 2.556 | 8.328 |
  | TN2 | 30.499 | 3.389 | 7.128 |

![Ngoại lai tháng 11/2019](results/figures/fig_outliers_2019-11.png)

## 2. Các lựa chọn khác bài

| # | Điểm | Bài báo | Bản tái lập | Lý do |
|---|---|---|---|---|
| 1 | Lọc ngoại lai | Có loại, không nói cách | Loại x > 200 µg/m³ | Tái lập đúng 5 max của Bảng 2. Bộ lọc Hampel 5×MAD (phương án ban đầu) loại cả đỉnh thật, max lệch bài 4/5 năm. Hampel được giữ lại làm phân tích độ nhạy. **Hạn chế:** ngưỡng 200 được chọn ngược từ max của bài. |
| 2 | Giá trị 0 | Không nêu | Coi là thiếu | Bài có min theo giờ = 1,00 mọi năm; khi bỏ giá trị 0, min trung bình 24 giờ của 2019 ra đúng 3,25 như bài |
| 3 | Điền thiếu | "Hồi quy tuyến tính" | Nội suy tuyến tính theo thời gian | Cách hiểu gần nhất câu chữ trong bài |
| 4 | Ngày thiếu trên 10 giờ | "Loại bỏ" | Giữ trong chuỗi, bỏ khỏi nhãn huấn luyện và đánh giá | Giữ cửa sổ 24 giờ liên tục |
| 5 | Chuẩn hóa | MinMax fit trên toàn chuỗi | Fit chỉ trên giai đoạn huấn luyện | Tránh rò rỉ thông tin tập kiểm tra |
| 6 | ARIMA trên tập kiểm tra | Không nêu | Dự báo từng giờ, tham số cố định, cập nhật giá trị thực đo | Dự báo cả năm một lần sẽ rất kém |
| 7 | Grid Search LR/RF | Có nhắc, không nêu lưới | Dùng đúng Bảng 1 | Bài không cho lưới |
| 8 | Học sâu: epoch, batch, validation, activation | Không nêu | Tối đa 30 epoch, early stopping 5, batch 64, val = 10% cuối, relu | Mặc định hợp lý |
| 9 | Mốc so sánh | Không có | Thêm "giờ sau = giờ trước" | Để biết mô hình thực sự học thêm được bao nhiêu |
| 10 | AQI ngày | Không nêu khung ngày | 01:00 → 00:00 hôm sau, đủ 24 giờ | Đúng định nghĩa của QĐ 1459/QĐ-TCMT mục 2.2.2 |
| 11 | AQI giờ từ dự báo | Không nêu | Nowcast trên chuỗi dự báo thuần | Trộn giá trị thực đo vào Nowcast sẽ làm tỷ lệ khớp cao giả tạo |
| 12 | Dòng trùng giờ (lỗi đổi giờ mùa hè của Mỹ, 3 cặp) | Không nêu | Giữ dòng đầu | Ảnh hưởng không đáng kể |

## 3. Thống kê mô tả (Bảng 2)

Nguồn: `src/03_describe.py`, `results/tables/table2_descriptive.csv`. Mỗi ô ghi Mean / SD / Median / Min / Max; trong ngoặc là số của bài khi khác bài.

| Năm | Trung bình 24 giờ | Theo giờ |
|---|---|---|
| 2018 | 26,30 / 12,04 / 23,46 / 4,27 (3,40) / 68,08 | 26,44 (26,31) / 17,55 / 22 / 1 / 168 |
| 2019 | 26,37 (25,79) / 13,67 (12,36) / 22,75 / 3,25 / 92,62 (98,32) | 25,75 / 16,90 / 21 / 1 / 196 |
| 2020 | 23,00 / 9,40 / 21,06 / 1,56 (7,46) / 63,58 | 23,12 / 13,96 / 19 (20) / 1 / 132 |
| 2021 | 22,05 / 10,77 / 19,85 / 6,62 / 87,42 | 22,11 / 14,75 / 19 / 1 / 167 |
| 2022 | 23,82 / 10,94 / 20,75 / 8,42 (7,29) / 125,00 | 23,53 / 14,35 (13,44) / 20 / 1 / 147 |
| 2018–2022 | 24,32 / 11,59 / 21,67 / 1,56 (3,25) / 125,00 | 24,21 / 15,68 / 20 / 1 / 196 |

**Nhận xét:**
- Mean, median và max gần như khớp bài. Có 7 ô lệch trên 5%, chủ yếu ở cột min của trung bình 24 giờ, là những ngày có rất ít giờ hợp lệ.
- **Kruskal–Wallis** trên trung bình 24 giờ giữa 5 năm: H = 36,47, **p = 2,3·10⁻⁷**. Bài ghi p > 0,05. Kết luận này của bài không tái lập được: trung vị giảm dần từ 23,5 (2018) xuống 19,9 (2021).
- **Mùa:** tháng 1 cao nhất (35,7), tháng 8 thấp nhất (17,9).
- **Trong ngày:** thấp nhất lúc 1h (20,5), đỉnh lúc **8h** (31,1); bài ghi đỉnh 9h. Riêng tháng 1 đỉnh đúng lúc 9h (51,4).
- **Tháng 7–9/2021** (giãn cách COVID-19): trung bình **12,67 µg/m³**. Các năm khác cùng kỳ dao động 18,5–22,0.

![Hình 5](results/figures/fig5_monthly_mean.png)
![Hình 6](results/figures/fig6_month_hour.png)

## 4. Kết quả dự báo (Bảng 3)

Nguồn: `src/08_evaluate.py`, `results/tables/metrics_table.csv`. Chỉ số tính trên µg/m³, chỉ các giờ không thuộc ngày xấu (TN1: 8.328 giờ; TN2: 7.128 giờ). Mỗi ô ghi R² / MAE / RMSE / MAPE; trong ngoặc là số của bài.

| Mô hình | TN1 (kiểm tra 2021) | TN2 (kiểm tra 2022) |
|---|---|---|
| ARIMA(5,1,1) | 0,702 (0,64) / 5,56 (6,00) / 8,05 (8,82) / 34,7% (41%) | 0,610 (0,58) / 6,08 (5,55) / 8,94 (8,55) / 34,8% (30%) |
| LR | 0,705 (0,70) / 5,56 (5,65) / 8,01 (8,15) / 35,8% (40%) | 0,618 (0,61) / 6,03 (5,47) / 8,86 (8,29) / 34,6% (30%) |
| RF | 0,700 (0,69) / 5,56 (5,64) / 8,07 (8,17) / 36,2% (40%) | 0,615 (0,62) / 5,99 (5,44) / 8,89 (8,20) / 34,5% (30%) |
| LSTM | 0,707 (0,70) / 5,45 (5,51) / 7,99 (8,11) / 33,4% (37%) | 0,612 (0,62) / 5,98 (5,36) / 8,92 (8,27) / 32,7% (29%) |
| Bi-LSTM | 0,707 (0,70) / 5,52 (5,51) / 7,99 (8,09) / 35,9% (37%) | 0,615 (0,62) / 5,95 (5,38) / 8,89 (8,28) / 32,8% (29%) |
| CNN+Bi-LSTM | 0,709 (0,70) / 5,49 (5,52) / 7,96 (8,08) / 35,8% (37%) | 0,615 (0,62) / 5,98 (5,37) / 8,89 (8,21) / 32,9% (29%) |
| *Giờ trước (mốc, không có trong bài)* | *0,656 / 5,89 / 8,65 / 35,8%* | *0,541 / 6,51 / 9,71 / 36,5%* |

**TN1 khớp bài.** R² chênh với bài không quá 0,01, trừ ARIMA: ARIMA của bản tái lập tốt hơn bài rõ rệt, có thể do cách dự báo từng giờ. 4 hạng đầu theo RMSE giống bài: CNN+Bi-LSTM < Bi-LSTM < LSTM < LR.

**TN2 lệch có hệ thống.** R² khớp bài, nhưng mọi mô hình đều có MAE cao hơn 10–12%, MSE cao hơn 14–18% và MAPE cao hơn 13–16%. Vì cả 6 mô hình lệch theo cùng một kiểu, nguyên nhân nằm ở tập giờ đánh giá năm 2022 (68 ngày xấu), không ở mô hình. Thử với LR (`results/tables/metrics_eval_set_sensitivity.csv`):
- Khi tính trên cả 8.760 giờ, gồm cả giờ đã nội suy, MAE (5,16), MSE (66,8) và MAPE (29,0%) tiến sát bài.
- Nhưng khi đó R² lại thành 0,687, cao hơn bài xa.

Vì vậy cách bài chọn tập giờ đánh giá năm 2022 không tái lập được chính xác.

![Hình 8](results/figures/fig8_scatter.png)
![Hình 9](results/figures/fig9_daily_2021.png)

**Sai số ở các giờ ô nhiễm cao** (thực đo > 50 µg/m³; TN1 400 giờ, TN2 367 giờ; nguồn `results/tables/metrics_high_pm.csv`):
- **Mọi mô hình đều đoán thấp.** Sai số có dấu từ −11,9 đến −15,1 µg/m³, và 75–89% số giờ bị đoán thấp hơn thực tế. MAE ở các giờ này là 15,3–17,6.
- Mốc "giờ trước" có MAE 14,0 (TN1) và 15,9 (TN2), thấp hơn mọi mô hình; sai số có dấu chỉ khoảng −7,5 đến −7,9. Các mô hình kéo dự báo về gần mức trung bình, nên càng sai ở chính những giờ cần cảnh báo.

**MAPE theo tháng năm 2021** (`results/tables/metrics_monthly_2021.csv`):
- Với CNN+Bi-LSTM, MAPE tháng 7–9 là 50,7%, các tháng khác là 30,4%. Ba tháng này chiếm 26,5% số giờ nhưng 37,6% tổng sai số tương đối.
- MAE của tháng 7–9 lại thấp nhất năm (3,9–4,6). MAPE cao vì nồng độ thấp (trung bình 11,5–13,6), nên cùng một sai số tuyệt đối thành sai số phần trăm lớn.

## 5. Độ ổn định theo seed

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

## 6. VN_AQI

Hàm Nowcast và VN_AQI được viết theo QĐ 1459/QĐ-TCMT. Bảng ngưỡng của PM2.5 đã đối chiếu với văn bản gốc và khớp Phụ lục C. AQI ngày dùng cùng bảng ngưỡng. Có 8 test đơn vị, gồm cả ví dụ mẫu Nowcast = 20,3 của Quyết định; cả 8 đều qua (`tests/test_aqi.py`). Kết quả dưới đây là của CNN+Bi-LSTM (`src/09_aqi.py`).

**Tỷ lệ khớp mức AQI theo giờ** (chuẩn hóa theo mức thực đo; trong ngoặc là số giờ thực đo):

| Mức | TN1 | TN2 | Bài báo |
|---|---|---|---|
| Tốt | 95,8% (5.847) | 94,8% (4.826) | ~96% |
| Trung bình | 80,3% (2.106) | 71,7% (1.951) | ~80% |
| Kém | 57,6% (302) | 61,7% (277) | ~55% |
| Xấu | 50,0% (42)* | 40,0% (30)* | 63% / 28% |
| Khớp tổng thể | 90,2% | 86,9% | |

\* Dưới 50 giờ, nên tỷ lệ khớp không ổn định. Không có giờ Rất xấu hay Nguy hại.

- **Lệch về mức thấp hơn.** Tỷ lệ giờ bị dự báo thấp hơn mức thật (6,6% và 8,8%) gấp đôi tỷ lệ bị dự báo cao hơn (3,2% và 4,3%). Có 37–42% giờ Kém và 50–60% giờ Xấu bị dự báo tụt xuống một mức.
- **Nhận định "TN2 đánh giá quá cao mức Kém vào tháng 1 và 12/2022" không được xác nhận.** Tỷ lệ Kém thực đo so với dự báo là 13,1% / 12,0% ở tháng 1 và 13,1% / 11,3% ở tháng 12.
- **AQI ngày** (ngày 01:00–00:00, đủ 24 giờ):
  - TN1: 343 ngày, khớp 97,4% (Tốt 232/234; Trung bình 101/105; Kém 1/3; Xấu 0/1).
  - TN2: 289 ngày, khớp 93,4% (Tốt 188/189; Trung bình 81/95; Kém 1/5).
- **Hình 7:** AQI tháng 1 cao nhất lúc **10h (91,9)**. Trung bình khung 7–11h là 87,2, khung 16–23h là 62,0. Hình 7 của bài đặt đỉnh vào 16–23h, mâu thuẫn với chính Hình 6a của bài. Hình của bài nhiều khả năng bị lệch trục giờ; độ lệch khoảng 7 giờ, khớp với múi giờ UTC+7. Đây là giả thuyết, chưa kiểm chứng.

![Hình 7](results/figures/fig7_aqi_month_hour.png)
![Hình 10 – TN1](results/figures/fig10_aqi_confusion_tn1.png)
![Hình 10 – TN2](results/figures/fig10_aqi_confusion_tn2.png)
![Hình 11 – TN2](results/figures/fig11_aqi_monthly_tn2.png)

## 7. Trả lời hai mục tiêu của bài

**(1) Mô hình nào dự báo PM2.5 theo giờ tốt nhất?**

Không có mô hình nào tốt hơn rõ rệt.
- Với seed 42, CNN+Bi-LSTM có RMSE thấp nhất ở TN1 (7,96), còn LR thấp nhất ở TN2 (8,86).
- Tuy vậy, 5 mô hình (trừ ARIMA) chỉ chênh nhau 0,11 RMSE ở TN1 và 0,07 ở TN2, nhỏ hơn nhiều so với dao động 0,34 khi chỉ đổi seed của CNN+Bi-LSTM.
- Vì vậy, kết luận của bài rằng mô hình học sâu tốt hơn không được dữ liệu ủng hộ. Hồi quy tuyến tính trên 24 lag, vốn tất định và huấn luyện dưới 1 giây, cho kết quả tương đương.

So với mốc "giờ sau = giờ trước", các mô hình chỉ giảm RMSE 6,7–8,7%, tăng R² 0,045–0,077, và giảm MAE 5,6–8,6%. Phần lớn khả năng dự báo đến từ tính liên tục của chuỗi: hệ số lớn nhất của LR nằm ở lag t−1 (0,66).

**(2) Nồng độ dự báo có đủ tốt để xác định mức VN_AQI không?**
- **Đủ tốt ở các mức thường gặp.** Mức Tốt khớp khoảng 95%, mức Trung bình 72–80% theo giờ. Theo ngày, mức khớp tổng thể là 93–97%.
- **Chưa đủ ở các mức cần cảnh báo.** Mức Kém chỉ khớp 58–62% theo giờ, mức Xấu 40–50% (và chỉ có 30–42 giờ để đánh giá). Lỗi nghiêng về phía báo thấp hơn mức thật.
- Ở các giờ trên 50 µg/m³, mô hình đoán thấp trung bình 12–15 µg/m³, còn kém hơn cả mốc "giờ trước".
- Số ngày Kém và Xấu quá ít (1–5 ngày) nên không đánh giá được AQI ngày ở các mức này.

## 8. Hạn chế

- **Giãn cách COVID-19 năm 2021.** Tháng 7–9/2021 có nồng độ thấp bất thường (12,7 µg/m³). Hệ quả:
  - Năm kiểm tra của TN1 không đại diện cho năm bình thường.
  - MAPE của TN1 bị đẩy lên, vì tháng 7–9 chiếm 37,6% tổng sai số tương đối.
  - Tập validation của TN2 (25/07–31/12/2021) chứa trọn giai đoạn này, có thể làm early stopping lệch.
- **Dữ liệu 2022 thiếu nặng** (18,3%, 68 ngày xấu). Kết quả TN2 phụ thuộc vào cách chọn giờ đánh giá, và không tái lập được tập giờ mà bài đã dùng.
- **Ngưỡng ngoại lai 200 µg/m³ được chọn ngược từ max của bài.** Bộ lọc Hampel cũng được chạy lại để so sánh độ nhạy (`data/processed/pm25_hourly_clean_hampel.csv`), nhưng chưa huấn luyện lại mô hình trên dữ liệu này.
- **Bài không mô tả** cách điền thiếu, cách chọn giờ đánh giá, cách chạy ARIMA trên tập kiểm tra và siêu tham số huấn luyện. Các lựa chọn ở mục 2 có thể khác bài.
- **Chỉ 3 seed và chỉ cho một mô hình** (CNN+Bi-LSTM ở TN1). Chưa đo độ dao động theo seed của LSTM và Bi-LSTM.
- **TensorFlow chạy trên CPU** (oneDNN). Huấn luyện lại cùng seed có thể cho số hơi khác do sai số dấu phẩy động; notebook vì vậy mặc định nạp mô hình đã lưu.
- **Chuỗi đơn biến.** Không dùng khí tượng, nên khó bắt các đợt tăng đột ngột, đúng ở những giờ quan trọng cho cảnh báo.

## 9. Tái lập

```
py -3.12 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python src\make_notebook.py --execute   # chạy toàn bộ, nạp mô hình học sâu đã lưu
```

Hoặc chạy lần lượt các script `src/01_download.py` → `src/10_stability.py`. Đặt `SKIP_TRAIN = False` trong notebook để huấn luyện lại (khoảng 25 phút trên CPU).
