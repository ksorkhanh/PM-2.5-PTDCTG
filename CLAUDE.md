# Hướng dẫn cho Claude Code: tái lập bài báo dự báo PM2.5 theo giờ ở TP.HCM

> **Cách dùng file này:** đặt file vào thư mục dự án (có thể đổi tên thành `CLAUDE.md` để Claude Code tự đọc), rồi mở Claude Code và gõ:
> `Đọc HUONG_DAN_CLAUDE_CODE.md và bắt đầu Giai đoạn 0. Dừng ở mỗi CHECKPOINT để tôi duyệt.`

---

## 0. Quy tắc làm việc (Claude Code phải tuân thủ)

1. **Làm từng giai đoạn một.** Khi hết một giai đoạn, **DỪNG LẠI** ở mục `CHECKPOINT`, báo cáo đúng những gì mục đó yêu cầu, rồi **chờ người duyệt trả lời** "OK", "duyệt" hoặc yêu cầu sửa. Không tự chuyển sang giai đoạn sau.
2. **Không tự đổi các lựa chọn đã ghi trong Phụ lục D.** Nếu thấy một lựa chọn có vấn đề, hãy nêu ra ở checkpoint và đề xuất cách khác, nhưng không tự áp dụng.
3. **Ghi mọi quyết định** vào `DECISIONS.md`, mỗi dòng gồm ngày, giai đoạn, quyết định và lý do. Ghi cả quyết định do người duyệt đưa ra.
4. **Chỉ báo cáo con số do code thực sự in ra.** Không ước lượng, không bịa. Mỗi con số trong báo cáo phải chỉ rõ đến từ file hay script nào.
5. **Tái lập được:** cố định seed (`numpy`, `random`, `tensorflow`, `PYTHONHASHSEED`), ghi phiên bản thư viện vào `requirements.txt`.
6. **Tách code thành script** trong `src/` (mỗi giai đoạn một script), chạy được từ dòng lệnh. Notebook tổng hợp chỉ làm ở Giai đoạn 10.
7. **Việc tốn thời gian** (huấn luyện trên 5 phút): trước khi chạy, báo ước lượng thời gian và chờ duyệt.
8. Viết chú thích, báo cáo và tên hình **bằng tiếng Việt**. Tên biến trong code dùng tiếng Anh.
9. **Ghi nhật ký tiến độ** vào `PROGRESS.md` khi kết thúc mỗi giai đoạn, trước khi báo CHECKPOINT. Mỗi giai đoạn một mục `## Giai đoạn N. <tên> (ngày)`, gồm:
   - **Đã làm:** các bước đã thực hiện, lệnh hoặc script đã chạy.
   - **File tạo ra/sửa:** đường dẫn file dữ liệu, script, bảng, hình.
   - **Kết quả chính:** các con số do code in ra (ghi rõ nguồn).
   - **Vấn đề / chưa xong:** lỗi gặp phải, việc còn dở, điểm cần người duyệt quyết định.
   - **Trạng thái duyệt:** "Chờ duyệt" khi báo checkpoint; cập nhật thành "Đã duyệt" (kèm yêu cầu sửa nếu có) sau khi người duyệt trả lời.

---

## 1. Bối cảnh

**Bài báo:** Nguyen, T. N. T., Trinh, T. D., Vu, P. C. L. T., & Bao, P. T. (2024). *Statistical and machine learning approaches for estimating pollution of fine particulate matter (PM2.5) in Vietnam.* Journal of Environmental Engineering and Landscape Management, 32(4), 292–304. https://doi.org/10.3846/jeelm.2024.22361 (truy cập mở, CC BY 4.0).

**Mục tiêu:** dự báo nồng độ PM2.5 **của giờ kế tiếp** từ **24 giờ trước đó** (chuỗi đơn biến), so sánh 6 mô hình (ARIMA, LR, RF, LSTM, Bi-LSTM, CNN+Bi-LSTM) trong 2 thí nghiệm, rồi dùng nồng độ dự báo để tính **VN_AQI**.

**Hai thí nghiệm:**

| | Huấn luyện | Kiểm tra |
|---|---|---|
| TN1 | 00h 01/01/2018 – 23h 31/12/2020 | cả năm 2021 |
| TN2 | 00h 01/01/2018 – 23h 31/12/2021 | cả năm 2022 |

---

## 2. Cấu trúc thư mục

```
pm25_hcmc/
├── HUONG_DAN_CLAUDE_CODE.md   (file này)
├── DECISIONS.md
├── PROGRESS.md                (nhật ký tiến độ từng giai đoạn)
├── requirements.txt
├── data/raw/                  (5–6 file YTD gốc, không sửa)
├── data/processed/            (chuỗi đã làm sạch, tập train/test)
├── src/                       (01_download.py, 02_clean.py, ...)
├── models/                    (mô hình đã huấn luyện)
├── results/tables/            (CSV)
├── results/figures/           (PNG)
├── REPORT.md
└── pm25_hcmc_reproduction.ipynb
```

---

## 3. Các giai đoạn

### Giai đoạn 0. Môi trường

- Python 3.10–3.12. Thư viện: `numpy pandas scipy matplotlib scikit-learn statsmodels pmdarima tensorflow` (Keras đi kèm TensorFlow).
- Tạo môi trường ảo, cài đặt, rồi ghi `pip freeze > requirements.txt`.
- Kiểm tra số lõi CPU và có GPU hay không.

**CHECKPOINT 0:** báo phiên bản Python và các thư viện trên, số CPU, có GPU không, và cây thư mục đã tạo.

---

### Giai đoạn 1. Tải và ghép dữ liệu

**Nguồn dữ liệu:** trang dữ liệu đại sứ quán trên AirNow đã bị gỡ từ 03/2025. Hãy dùng bản lưu trên GitHub, giữ nguyên định dạng gốc của AirNow:

```
https://raw.githubusercontent.com/dolekhanhdang/Air-Quality-Data-from-U.S.-Embassies/main/Data/HoChiMinhCity/<NĂM>/HoChiMinhCity_PM2.5_<NĂM>_YTD.csv
```

Tải các năm **2017 đến 2022**. File 2017 chỉ để lấy giờ 00:00 ngày 01/01/2018, vì giờ này nằm ở dòng cuối của file 2017. Lưu file gốc vào `data/raw/`.

**Các cột:** `Site, Parameter, Date (LT), Year, Month, Day, Hour, NowCast Conc., AQI, AQI Category, Raw Conc., Conc. Unit, Duration, QC Name`

**Việc cần làm:**
1. Đọc `Date (LT)` (giờ địa phương) với định dạng `%Y-%m-%d %I:%M %p`.
2. Ghép các file, bỏ dòng trùng thời gian, sắp xếp, cắt lấy đoạn `2018-01-01 00:00` đến `2022-12-31 23:00`.
3. Giá trị hợp lệ là `Raw Conc.` khi `QC Name == "Valid"` **và** giá trị ≥ 0. Mọi giá trị khác, kể cả -999, đặt là NaN.
   > **Cập nhật 22/12/2026 (người duyệt đồng ý):** đổi thành giá trị **> 0** (0 coi là thiếu), vì bài có min theo giờ = 1,00. Số giờ hợp lệ thành 40.822, tỷ lệ thiếu 6,85%, ngày xấu 116 (2020: 3). Các số đối chiếu bên dưới là của quy tắc cũ ≥ 0.
4. `asfreq("h")` để có đủ mọi giờ. Lưu `data/processed/pm25_hourly_raw.csv`.

**Kết quả đối chiếu** (đã chạy thử, code của bạn phải ra đúng các số này):
- Tổng số giờ: **43.824**
- Số giờ hợp lệ: **40.878**
- Tỷ lệ thiếu: **6,72%**. Bài báo ghi khoảng 3%, chênh lệch này cần nêu trong báo cáo.
- Trung bình theo giờ của từng năm (trước khi lọc ngoại lai): 2018: 26,40; 2019: 25,86; 2020: 23,10; 2021: 22,09; 2022: 23,52 µg/m³.

**CHECKPOINT 1:** báo các con số trên và bảng số giờ hợp lệ theo năm, theo tháng. Nêu tháng nào có tỷ lệ thiếu trên 10%.

---

### Giai đoạn 2. Lọc ngoại lai, điền thiếu, đánh dấu ngày xấu

> **Cập nhật 22/12/2026:** phương án chính của D1 đổi thành ngưỡng tuyệt đối x > 200 µg/m³ (xem Phụ lục D và DECISIONS.md). Mô tả Hampel + D1b dưới đây giữ lại cho phân tích độ nhạy.

**2a. Lọc ngoại lai (lựa chọn D1):** dùng bộ lọc Hampel.
- Trung vị trượt, cửa sổ 25 giờ, đặt giữa, `min_periods=12`.
- MAD trượt cùng cửa sổ, nhân hệ số 1,4826, chặn dưới ở 1,0 µg/m³.
- Đánh dấu ngoại lai khi `|x − trung vị| > 5 × MAD`, rồi đặt các giá trị đó thành NaN.

**Đã chạy thử:** Hampel loại **337 giờ**, nhưng **không loại** được 2 đỉnh cô lập ngày 08/11/2019:
- 16:00 = 437 µg/m³ (giờ trước 109, giờ sau 99)
- 19:00 = 377 µg/m³ (giờ trước 110, giờ sau 108)

Hampel bỏ sót hai đỉnh này vì gần đó có giờ thiếu và nồng độ nền cao. Bài báo ghi max năm 2019 là 196, chứng tỏ bài đã loại chúng.

→ **Bổ sung quy tắc đỉnh đơn (D1b):** coi là ngoại lai nếu `x > 150` **và** `x > 2,5 ×` giá trị lớn hơn trong hai giờ liền kề (bỏ qua NaN). **Báo ở checkpoint** quy tắc này bắt được những giờ nào trước khi áp dụng.

**2b. Ngày xấu:** đếm số giờ NaN mỗi ngày, tính sau khi lọc ngoại lai. Ngày có **trên 10 giờ thiếu** là "ngày xấu". Đã chạy thử: **115 ngày** (2018: 7; 2019: 20; 2020: 2; 2021: 18; **2022: 68**).

**2c. Điền thiếu (lựa chọn D2):** nội suy tuyến tính theo thời gian (`interpolate(method="time", limit_direction="both")`).

**2d. Cách xử lý ngày xấu (lựa chọn D3):** vẫn giữ trong chuỗi để cửa sổ 24 giờ liên tục, nhưng **không dùng làm nhãn (đích)** khi huấn luyện và khi đánh giá. Lưu cột `bad_day` (True/False).

Lưu `data/processed/pm25_hourly_clean.csv` với các cột `pm25_raw, pm25_clean, pm25, bad_day`.

**CHECKPOINT 2:**
- Số giờ bị Hampel loại, số giờ bị quy tắc đỉnh đơn bắt (liệt kê thời điểm và giá trị nếu ít hơn 20).
- Max theo năm sau lọc, so với bài: 168 / 196 / 132 / 167 / 147.
- Số ngày xấu theo năm.
- Hình `results/figures/fig_outliers_2019-11.png`: chuỗi gốc và chuỗi đã lọc trong tuần có đỉnh.
- Cảnh báo riêng: năm 2022 (tập kiểm tra của TN2) có 68 ngày xấu.

---

### Giai đoạn 3. Mô tả dữ liệu (Bảng 2, Hình 5–7)

1. **Bảng 2:** cho từng năm và cả giai đoạn, tính mean, SD, median, min, max của (a) trung bình 24 giờ và (b) số liệu theo giờ. Dùng chuỗi đã lọc, **trước khi điền thiếu**. Lưu `results/tables/table2_descriptive.csv` kèm cột số liệu của bài (Phụ lục B).
2. **Kiểm định Kruskal–Wallis** (ANOVA theo hạng) giữa 5 năm, trên trung bình 24 giờ. Bài báo ghi p > 0,05.
3. **Hình 5:** trung bình theo tháng, 2018–2022.
4. **Hình 6:** (a) bản đồ nhiệt tháng × giờ, (b) đường trung bình theo giờ trong ngày. Bài báo: thấp nhất lúc 1–2h, đỉnh lúc 9h.
5. **Hình 7:** bản đồ nhiệt tháng × giờ của VN_AQI giờ (trung bình 2018–2022). Dùng hàm ở Giai đoạn 9, nên có thể làm hình này sau Giai đoạn 9.
   **Đối chiếu bắt buộc:** trong Hình 7 của bài, AQI tháng 1 cao nhất vào 16–23h, nhưng Hình 6a của bài cho thấy nồng độ tháng 1 cao nhất vào buổi sáng (7–11h). Vẽ hình của bạn với cùng thang màu (30–100), rồi báo giờ có AQI cao nhất của tháng 1. Kết luận xem hình của bài có bị lệch trục giờ không.
6. **Ghi chú COVID-19:** Hình 5 của bài cho thấy tháng 7–9/2021 thấp bất thường (khoảng 11–13 µg/m³). Đây là thời kỳ giãn cách xã hội ở TP.HCM. In trung bình tháng 7–9 của từng năm để xác nhận.

**CHECKPOINT 3:** bảng so sánh với Bảng 2 của bài (chênh lệch từng ô), p-value Kruskal–Wallis, các hình, và trả lời:
- Giờ đỉnh và các tháng cao/thấp có khớp bài không?
- Kết quả đối chiếu Hình 7.
- Mức thấp bất thường của tháng 7–9/2021.

---

### Giai đoạn 4. Chuẩn bị dữ liệu học có giám sát

1. **Chuẩn hóa (lựa chọn D4):** `MinMaxScaler` về [0, 1], **fit chỉ trên tập huấn luyện** của từng thí nghiệm. Bài báo chuẩn hóa trên toàn chuỗi; cách đó làm rò rỉ thông tin của tập kiểm tra.
2. **Cửa sổ trượt:** mỗi mẫu có X = 24 giờ trước `[t−24, …, t−1]`, y = giờ `t`.
3. Mẫu thuộc tập kiểm tra khi `t` nằm trong năm kiểm tra. Cửa sổ đầu tiên của năm kiểm tra được phép dùng các giờ cuối năm trước.
4. Bỏ mẫu có `t` thuộc ngày xấu (D3).
5. **Tập kiểm định (validation)** cho mô hình học sâu: 10% mẫu **cuối** của tập huấn luyện, giữ đúng thứ tự thời gian, **không xáo trộn**.
6. Lưu dưới dạng `.npz` cho từng thí nghiệm.

**CHECKPOINT 4:** kích thước X_train, y_train, X_val, X_test cho TN1 và TN2, số mẫu bị bỏ do ngày xấu, in 2 mẫu đầu của tập kiểm tra (giá trị gốc, chưa chuẩn hóa) để người duyệt kiểm tra cửa sổ.

---

### Giai đoạn 5. ARIMA

1. `pmdarima.auto_arima` trên chuỗi huấn luyện (đơn vị gốc µg/m³, đã điền thiếu): `start_p=1, max_p=5, start_q=1, max_q=5, d=1, seasonal=False, stepwise=True, information_criterion="aic"`, ước lượng bằng MLE.
2. **Cách dự báo (lựa chọn D5):** giữ nguyên tham số đã ước lượng, dự báo **từng bước 1 giờ** trên năm kiểm tra. Sau mỗi giờ, cập nhật giá trị thực đo vào trạng thái mô hình mà không ước lượng lại. Dùng `statsmodels` `ARIMA(...).fit()` rồi `.apply()` hoặc `.append(refit=False)` lên chuỗi kiểm tra, sau đó lấy `predict()` một bước.
3. Đánh giá trên các giờ không thuộc ngày xấu.

**CHECKPOINT 5:** báo bậc (p, d, q) chọn được cho TN1 và TN2, thời gian chạy, 5 chỉ số. So với bài: ARIMA có R² 0,64 / 0,58.

---

### Giai đoạn 6. LR và RF

- **LR:** `LinearRegression(fit_intercept=True)` trên X (24 lag).
- **RF:** `RandomForestRegressor(n_estimators=100, max_depth=9, max_features=1.0, n_jobs=-1, random_state=SEED)`. `max_features="auto"` trong bài tương đương `1.0` ở sklearn mới.
- **Grid Search (tùy chọn D6):** bài nói có dùng nhưng không nêu lưới. Mặc định: dùng **đúng tham số Bảng 1**, không tìm lưới. Nếu người duyệt muốn, thêm `GridSearchCV` với `TimeSeriesSplit(n_splits=3)` trên `max_depth ∈ {6, 9, 12}`.
- Dự đoán trên dữ liệu đã chuẩn hóa, rồi **đảo chuẩn hóa** trước khi tính chỉ số.
- **Lưu ý:** scikit-learn từ bản 1.9 có thể tự loại cột có phương sai quá nhỏ trong `LinearRegression`. Dữ liệu đã MinMax nên không gặp vấn đề này, nhưng vẫn kiểm tra `coef_` đủ 24 hệ số.

**CHECKPOINT 6:** 5 chỉ số cho LR và RF ở cả hai thí nghiệm, thời gian chạy, đặt cạnh số của bài.

---

### Giai đoạn 7. LSTM, Bi-LSTM, CNN+Bi-LSTM (Keras)

**Kiến trúc theo Bảng 1 của bài:**

```python
# LSTM
Sequential([Input((24, 1)), LSTM(64), Dropout(0.2), Dense(1)])

# Bi-LSTM
Sequential([Input((24, 1)),
            Bidirectional(LSTM(128, return_sequences=True)), Dropout(0.2),
            Bidirectional(LSTM(64)), Dropout(0.2),
            Dense(1)])

# CNN + Bi-LSTM — theo HÌNH 4 của bài (sơ đồ Keras), không theo cách đọc Bảng 1
# Input (24,1) → Conv1D (24,256) → Bidirectional(LSTM) (24,256)
# → GlobalAveragePooling1D (256) → Dropout → Dense 64 → Dense 32 → Dense 1
Sequential([Input((24, 1)),
            Conv1D(256, kernel_size=1, activation="relu"),
            Bidirectional(LSTM(128, return_sequences=True)),   # 2 chiều × 128 = 256
            GlobalAveragePooling1D(),
            Dropout(0.2),
            Dense(64, activation="relu"), Dense(32, activation="relu"), Dense(1)])
```

Kiểm tra bắt buộc: `model.summary()` phải ra đúng các kích thước đầu ra như Hình 4: `(None, 24, 256)` → `(None, 24, 256)` → `(None, 256)` → `(None, 64)` → `(None, 32)` → `(None, 1)`. Đưa bảng `summary()` này vào CHECKPOINT 7a.

**Huấn luyện (lựa chọn D7):** `optimizer="adam"`, `loss="mae"`, `batch_size=64`, `epochs` tối đa 30, `EarlyStopping(monitor="val_loss", patience=5, restore_best_weights=True)`, `shuffle=True` trong mỗi epoch (các mẫu đã là cửa sổ độc lập). Seed cố định. Kích hoạt (activation) của Conv1D và Dense ẩn không có trong bài, nên chọn `relu` và ghi vào DECISIONS.md.

**Bắt buộc chạy thử trước:**
1. Chạy **2 epoch LSTM ở TN1**, đo thời gian mỗi epoch.
2. Ước lượng tổng thời gian cho 3 mô hình × 2 thí nghiệm × 30 epoch.
3. **CHECKPOINT 7a:** báo ước lượng thời gian và chờ duyệt. Người duyệt có thể chọn giảm số epoch.

Sau khi được duyệt, chạy đủ. Lưu mô hình vào `models/`, lưu lịch sử loss vào `results/tables/history_<model>_<tn>.csv`.

**CHECKPOINT 7b:** số epoch thực chạy của từng mô hình, epoch tốt nhất, hình đường cong loss train và val, 5 chỉ số trên tập kiểm tra.

---

### Giai đoạn 8. Đánh giá tổng hợp (Bảng 3, Hình 8–9)

1. Hàm chỉ số (trên µg/m³, chỉ các giờ không thuộc ngày xấu):
   - `R2 = 1 − Σ(y−ŷ)² / Σ(y−ȳ)²`
   - `MAE = mean|y−ŷ|`
   - `MSE = mean(y−ŷ)²`
   - `RMSE = √MSE`
   - `MAPE = mean|y−ŷ| / y × 100%`
2. **Mốc so sánh "giờ sau = giờ trước" (D8, không có trong bài):** dự báo ŷ_t = y_{t−1}. Đưa vào bảng, đánh dấu rõ là mốc tham chiếu.
3. `results/tables/metrics_table.csv`: mỗi dòng là một cặp mô hình × thí nghiệm, có 5 chỉ số tự tính và 5 chỉ số của bài (Phụ lục B) đặt cạnh nhau.
4. **Hình 8:** biểu đồ tán xạ thực đo và dự báo, 6 mô hình × 2 thí nghiệm, có đường 1:1.
5. **Hình 9:** trung bình ngày của thực đo và dự báo trong năm 2021, mỗi mô hình một ô.
6. **Sai số riêng ở giờ ô nhiễm cao (bổ sung, không có trong bài):** với các giờ có thực đo > 50 µg/m³, tính số giờ, MAE và **sai số trung bình có dấu** (mean(ŷ − y); âm nghĩa là đoán thấp), cho từng mô hình × thí nghiệm. Lưu `results/tables/metrics_high_pm.csv`. Lý do: Hình 8 và Hình 10 của bài cho thấy mọi mô hình đều đoán thấp các đỉnh, mà đây là những giờ quan trọng nhất cho việc cảnh báo.
7. **Sai số theo tháng của năm 2021:** tính MAE và MAPE theo tháng, rồi xem MAPE cao của TN1 có tập trung vào tháng 7–9 (giãn cách COVID, nồng độ thấp) không.

**CHECKPOINT 8:** bảng so sánh đầy đủ và 2 hình. Trả lời 3 câu:
- Thứ hạng các mô hình có giống bài không?
- Các mô hình hơn mốc "giờ sau = giờ trước" được bao nhiêu?
- Chỗ nào lệch bài trên 10%, và lý do có thể là gì?

Kèm thêm: bảng sai số ở giờ > 50 µg/m³ và bảng MAPE theo tháng năm 2021.

---

### Giai đoạn 9. VN_AQI (Hình 10–11)

1. Viết hàm `nowcast_pm25` và `vn_aqi_pm25` theo **Phụ lục C**. Viết test đơn vị cho 3–4 giá trị tính tay.
2. Tính VN_AQI theo giờ từ (a) nồng độ thực đo và (b) nồng độ dự báo của **CNN+Bi-LSTM**, cho cả hai thí nghiệm.
3. Xếp mức theo 6 nhóm: Tốt (0–50), Trung bình (51–100), Kém (101–150), Xấu (151–200), Rất xấu (201–300), Nguy hại (>300).
4. **Hình 10:** ma trận nhầm lẫn giữa mức dự báo và mức thực đo, chuẩn hóa theo hàng (% của mức thực đo), mỗi thí nghiệm một hình. **Ghi rõ nhãn trục** ("Thực đo" ở trục dọc, "Dự báo" ở trục ngang), vì hình của bài không ghi. Trong mỗi ô, ghi cả phần trăm và **số giờ**.
5. **Bảng số giờ theo mức:** số giờ thực đo ở mỗi mức AQI, cho từng thí nghiệm. Lưu `results/tables/aqi_level_counts.csv`. Nếu một mức có ít hơn 50 giờ, ghi chú rằng tỷ lệ khớp ở mức đó không ổn định.
6. **Hình 11:** tỷ lệ các mức theo từng tháng, thực đo và dự báo. Kiểm tra nhận định của bài rằng TN2 đánh giá quá cao mức "Kém" vào tháng 1 và 12/2022: báo tỷ lệ "Kém" thực đo và dự báo của hai tháng này.
7. **AQI theo ngày (mục 2.6 của bài có tính, phiên bản trước của hướng dẫn bỏ sót):**
   - Tính VN_AQI ngày từ **trung bình 24 giờ** của nồng độ, cho cả thực đo và dự báo.
   - Dùng bảng ngưỡng của Phụ lục C, nhưng **phải kiểm tra Quyết định 1459/QĐ-TCMT** xem AQI ngày của PM2.5 có dùng cùng bảng ngưỡng với AQI giờ không. Nếu khác, báo ở checkpoint.
   - Chỉ tính cho ngày không phải ngày xấu.
   - Đầu ra: ma trận khớp mức theo ngày cho từng thí nghiệm, lưu `results/tables/aqi_daily_agreement_<tn>.csv`, kèm số ngày ở mỗi mức.

**CHECKPOINT 9:**
- Tỷ lệ khớp từng mức theo giờ, so với bài: Tốt cao nhất (khoảng 96%), Trung bình khoảng 80%, Kém khoảng 55%, Xấu 63% ở TN1 và 28% ở TN2.
- Số giờ ở mỗi mức, và nhận xét độ tin cậy của từng tỷ lệ.
- Kết quả kiểm tra nhận định về tháng 1 và 12/2022.
- Ma trận khớp mức theo ngày.
- Các hình và kết quả test đơn vị.
- Sai lệch có xu hướng về mức thấp hơn (bỏ sót giờ ô nhiễm) như bài không?

---

### Giai đoạn 10. Kiểm tra độ ổn định, báo cáo, notebook

1. Chạy lại **CNN+Bi-LSTM ở TN1 với 2 seed khác**. Báo độ dao động của RMSE và R². Đây là cơ sở để kết luận chênh lệch giữa các mô hình có ý nghĩa hay không.
2. Viết `REPORT.md` (tiếng Việt):
   - Dữ liệu
   - Các lựa chọn khác bài (từ DECISIONS.md)
   - Bảng 2 và Bảng 3 so sánh
   - VN_AQI (giờ và ngày)
   - **Trả lời trực tiếp 2 mục tiêu của bài:**
     (1) Mô hình nào dự báo PM2.5 theo giờ tốt nhất, hơn mốc "giờ sau = giờ trước" bao nhiêu, và chênh lệch giữa các mô hình có lớn hơn độ dao động theo seed không?
     (2) Nồng độ dự báo có đủ tốt để xác định mức VN_AQI giờ và ngày không, nhất là ở các mức Kém và Xấu?
   - Hạn chế, bao gồm ảnh hưởng của giai đoạn giãn cách COVID-19 năm 2021
   - Hình nhúng bằng `![...](results/figures/...)`
3. Tạo `pm25_hcmc_reproduction.ipynb` gọi lần lượt các script trong `src/`, với phần giải thích tiếng Việt giữa các ô. Chạy lại notebook từ đầu (hoặc với cờ `--skip-train` để nạp mô hình đã lưu) và xác nhận không lỗi.

**CHECKPOINT 10 (cuối):** đường dẫn các file giao nộp, độ dao động theo seed, và danh sách mọi chỗ khác bài kèm lý do.

---

## Phụ lục A. Siêu tham số (Bảng 1 của bài)

| Mô hình | Siêu tham số |
|---|---|
| ARIMA | p = 1–5, q = 1–5, d = 1; auto_arima; MLE |
| LR | fit_intercept = True, n_jobs = −1 |
| RF | n_estimators = 100, max_depth = 9, max_features = "auto" (tức 1.0), n_jobs = −1 |
| LSTM | Sequential; LSTM 64 đơn vị; Dropout 0,2; Dense 1; Adam; loss MAE |
| Bi-LSTM | Sequential; Bi-LSTM 128 và 64 đơn vị; Dropout 0,2; Dense 1; Adam; loss MAE |
| CNN+Bi-LSTM | Conv1D 256 bộ lọc, kernel 1; Bi-LSTM 128 đơn vị mỗi chiều (đầu ra 256), return_sequences; GlobalAveragePooling1D; Dropout 0,2; Dense 64, 32, 1; Adam; loss MAE (theo Hình 4) |

Đầu vào: 24 giờ trước. Đầu ra: 1 giờ kế tiếp. Chuẩn hóa: MinMaxScaler.

## Phụ lục B. Số liệu của bài để đối chiếu

**Bảng 2: PM2.5 (µg/m³).** Mỗi ô ghi Mean / SD / Median / Min / Max.

| Năm | Trung bình 24 giờ | Theo giờ |
|---|---|---|
| 2018 | 26,31 / 12,13 / 23,46 / 3,40 / 68,08 | 26,31 / 17,65 / 22,00 / 1,00 / 168,00 |
| 2019 | 25,79 / 12,36 / 22,73 / 3,25 / 98,32 | 25,82 / 17,20 / 21,00 / 1,00 / 196,00 |
| 2020 | 23,17 / 9,31 / 21,31 / 7,46 / 63,58 | 23,17 / 13,90 / 20,00 / 1,00 / 132,00 |
| 2021 | 22,37 / 10,86 / 20,04 / 6,96 / 87,42 | 22,38 / 14,89 / 19,00 / 1,00 / 167,00 |
| 2022 | 23,80 / 11,00 / 20,88 / 7,29 / 125,00 | 23,64 / 13,44 / 20,02 / 1,00 / 147,00 |
| 2018–2022 | 24,32 / 11,32 / 21,75 / 3,25 / 125,00 | 24,43 / 16,05 / 20,00 / 1,00 / 196,00 |

**Bảng 3: chỉ số đánh giá.** Mỗi ô ghi R² / MAE / MSE / RMSE / MAPE.

| Mô hình | TN1 (kiểm tra 2021) | TN2 (kiểm tra 2022) |
|---|---|---|
| ARIMA | 0,64 / 6,00 / 77,7 / 8,82 / 41% | 0,58 / 5,55 / 73,1 / 8,55 / 30% |
| LR | 0,70 / 5,65 / 66,4 / 8,15 / 40% | 0,61 / 5,47 / 68,8 / 8,29 / 30% |
| RF | 0,69 / 5,64 / 66,7 / 8,17 / 40% | 0,62 / 5,44 / 67,2 / 8,20 / 30% |
| LSTM | 0,70 / 5,51 / 65,8 / 8,11 / 37% | 0,62 / 5,36 / 68,4 / 8,27 / 29% |
| Bi-LSTM | 0,70 / 5,51 / 65,6 / 8,09 / 37% | 0,62 / 5,38 / 68,6 / 8,28 / 29% |
| CNN+Bi-LSTM | 0,70 / 5,52 / 65,4 / 8,08 / 37% | 0,62 / 5,37 / 67,5 / 8,21 / 29% |

Lưu ý: phần Tóm tắt và mục 3.2 của bài có vài con số không khớp với Bảng 3. **Đối chiếu theo Bảng 3.**

## Phụ lục C. VN_AQI cho PM2.5 (Quyết định 1459/QĐ-TCMT, 2019)

> **Claude Code phải kiểm tra lại** các ngưỡng và công thức dưới đây với văn bản gốc (Quyết định 1459/QĐ-TCMT ngày 12/11/2019 của Tổng cục Môi trường). Nếu khác, báo ở CHECKPOINT 9 trước khi dùng.

**Nowcast (12 giờ gần nhất, c₁ là giờ hiện tại):**
- `w* = c_min / c_max` trong 12 giờ.
- `w = w*` nếu `w* > 0,5`, ngược lại `w = 0,5`.
- `Nowcast = Σ wⁱ⁻¹·cᵢ / Σ wⁱ⁻¹` (i = 1..12).
- Chỉ tính khi có đủ dữ liệu ở ít nhất 2 trong 3 giờ gần nhất.

**Bảng quy đổi (nội suy tuyến tính):**

| BP (µg/m³) | 0 | 25 | 50 | 80 | 150 | 250 | 350 | 500 |
|---|---|---|---|---|---|---|---|---|
| I (AQI) | 0 | 50 | 100 | 150 | 200 | 300 | 400 | 500 |

`AQI = (I_{i+1} − I_i)/(BP_{i+1} − BP_i) × (Nowcast − BP_i) + I_i`, làm tròn thành số nguyên.

## Phụ lục D. Những điểm bài không nêu, và lựa chọn mặc định

| Mã | Vấn đề | Mặc định | Ghi chú |
|---|---|---|---|
| D1 | Cách lọc ngoại lai | **Ngưỡng tuyệt đối: loại x > 200 µg/m³** (đổi ngày 22/12/2026, người duyệt đồng ý) | Bài có loại ngoại lai nhưng không nói cách. Hampel 5×MAD loại cả đỉnh thật (max lệch bài 4/5 năm); ngưỡng > 200 loại 5 giờ, tái lập đúng cả 5 max Bảng 2. Hampel giữ làm phân tích độ nhạy (`--method hampel`) |
| D1b | Đỉnh đơn Hampel bỏ sót | Chỉ dùng trong phương án Hampel (độ nhạy) | Ngưỡng > 200 đã bắt cả 437 và 377 ngày 08/11/2019 |
| D2 | "Điền bằng hồi quy tuyến tính" | Nội suy tuyến tính theo thời gian | Diễn giải gần nhất của câu trong bài |
| D3 | Ngày thiếu trên 10 giờ | Giữ trong chuỗi, bỏ khỏi nhãn huấn luyện và đánh giá | Bài nói "loại bỏ" nhưng không nói cách |
| D4 | Fit scaler | Chỉ trên tập huấn luyện | Bài fit trên toàn chuỗi (rò rỉ) |
| D5 | ARIMA dự báo trên tập kiểm tra | Từng bước 1 giờ, tham số cố định | Dự báo cả năm một lần sẽ rất kém |
| D6 | Grid Search cho LR/RF | Không, dùng Bảng 1 | Bài không nêu lưới |
| D7 | Epoch, batch, validation, activation | 30 epoch, early stopping 5, batch 64, val 10% cuối, relu | Bài không nêu |
| D8 | Mốc so sánh | Thêm "giờ sau = giờ trước" | Không có trong bài, chỉ để tham chiếu |

## Phụ lục E. Những gì đã kiểm tra trước (ngày 20/12/2026)

- Kho GitHub có đủ file YTD cho TP.HCM từ 2016 đến 2024. Một số năm thiếu file MTD (ví dụ 2020 chỉ có tháng 8–12), nhưng **file YTD vẫn đủ 12 tháng**. Năm 2020 có dữ liệu hợp lệ 93,9–99,7% mỗi tháng.
- Mỗi file YTD bắt đầu từ 01:00 ngày 1/1. Giờ 00:00 ngày 1/1 nằm ở dòng cuối của file năm trước.
- Kết quả số liệu của Giai đoạn 1 và 2 ghi ở trên là từ lần chạy thử này.
