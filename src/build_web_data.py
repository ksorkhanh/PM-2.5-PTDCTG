"""Tạo các tập dữ liệu (JSON {rows, meta}) cho trang web tổng hợp dự án, từ kết quả đã có trong results/ và data/.

Mỗi file web/data/<id>.json gồm rows (bảng) và meta (mã nguồn script này + file đầu vào), để người xem kiểm tra được.
Chạy: python src/build_web_data.py
"""
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
TAB = ROOT / "results" / "tables"
OUT = ROOT / "web" / "data"
CODE = Path(__file__).read_text(encoding="utf-8")


DISPLAY_ROUND = {"R2": 3, "MAE": 2, "MSE": 1, "RMSE": 2, "MAPE": 1}


def round_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Làm tròn chỉ số theo đúng số chữ số trang web hiển thị."""
    df = df.copy()
    for k, nd in DISPLAY_ROUND.items():
        if k in df:
            df[k] = df[k].round(nd)
    return df


def clean(v):
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating, float)):
        return None if math.isnan(v) else round(float(v), 4)
    if isinstance(v, (np.bool_,)):
        return bool(v)
    return v


def save(name: str, df: pd.DataFrame, inputs: str) -> None:
    rows = [{k: clean(v) for k, v in r.items()} for r in df.to_dict("records")]
    meta = [{"label": "build_web_data.py", "value": CODE, "type": "code", "lang": "python"},
            {"label": "Input", "value": inputs}]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps({"rows": rows, "meta": meta}, ensure_ascii=False), encoding="utf-8")
    print(f"{name}: {len(rows)} dòng")


def main() -> None:
    raw = pd.read_csv(ROOT / "data" / "processed" / "pm25_hourly_raw.csv", index_col=0, parse_dates=True)["pm25_raw"]
    clean_df = pd.read_csv(ROOT / "data" / "processed" / "pm25_hourly_clean.csv", index_col=0, parse_dates=True)
    out_tab = pd.read_csv(TAB / "stage2_outliers.csv", parse_dates=["timestamp"])
    bad = pd.read_csv(TAB / "stage2_bad_days.csv", parse_dates=["ngay"])
    seeds = pd.read_csv(TAB / "seed_stability.csv")
    metrics = pd.read_csv(TAB / "metrics_table.csv")

    # --- Tổng quan (một dòng) ---
    models = metrics[~metrics["model"].str.startswith("Giờ trước")]
    no_arima = models[models["model"] != "ARIMA"]
    base = metrics[metrics["model"].str.startswith("Giờ trước")].set_index("exp")
    t1 = models[models["exp"] == "tn1"].set_index("model")
    overview = pd.DataFrame([{
        "tong_gio": len(raw),
        "gio_hop_le": int(raw.notna().sum()),
        "ty_le_thieu": round(100 * (1 - raw.notna().mean()), 2),
        "ngay_xau": len(bad),
        "ngay_xau_2022": int((bad["ngay"].dt.year == 2022).sum()),
        "ngoai_lai_loai": len(out_tab),
        "best_tn1_model": t1["RMSE"].idxmin(),
        "best_tn1_rmse": round(t1["RMSE"].min(), 3),
        "khoang_rmse_mo_hinh_tn1": round(no_arima[no_arima["exp"] == "tn1"]["RMSE"].pipe(lambda s: s.max() - s.min()), 3),
        "khoang_rmse_seed": round(seeds["RMSE"].max() - seeds["RMSE"].min(), 3),
        "rmse_moc_tn1": round(base.loc["tn1", "RMSE"], 3),
        "giam_rmse_toi_da_tn1_pct": round(100 * (1 - t1["RMSE"].min() / base.loc["tn1", "RMSE"]), 1),
        "so_mo_hinh": models["model"].nunique(),
    }])
    save("overview", overview, "data/processed/pm25_hourly_raw.csv, results/tables/stage2_outliers.csv, "
         "stage2_bad_days.csv, seed_stability.csv, metrics_table.csv")

    # --- Thiếu dữ liệu theo năm × tháng ---
    q = pd.read_csv(TAB / "stage1_valid_by_month.csv").rename(columns={"ty_le_thieu_%": "ty_le_thieu"})
    save("missing_month", q, "results/tables/stage1_valid_by_month.csv")

    # --- Theo năm ---
    yr = pd.DataFrame({"nam": raw.index.year}).assign(v=raw.notna().to_numpy()).groupby("nam")["v"]
    by_year = pd.DataFrame({"so_gio": yr.size(), "hop_le": yr.sum()})
    by_year["ty_le_thieu"] = (100 * (1 - by_year["hop_le"] / by_year["so_gio"])).round(2)
    by_year["ngay_xau"] = bad.groupby(bad["ngay"].dt.year).size().reindex(by_year.index, fill_value=0)
    by_year["tb_gio"] = clean_df["pm25_clean"].groupby(clean_df.index.year).mean().round(2)
    by_year["max_sau_loc"] = clean_df["pm25_clean"].groupby(clean_df.index.year).max()
    by_year["max_bai_bao"] = [168, 196, 132, 167, 147]
    save("by_year", by_year.reset_index(), "data/processed/pm25_hourly_raw.csv, pm25_hourly_clean.csv, "
         "results/tables/stage2_bad_days.csv; max_bai_bao: Bảng 2 của bài")

    # --- Ngoại lai bị loại ---
    o = out_tab.assign(thoi_diem=out_tab["timestamp"].dt.strftime("%d/%m/%Y %H:%M"))[["thoi_diem", "pm25_raw"]]
    save("outliers", o, "results/tables/stage2_outliers.csv")

    # --- Trung bình tháng (dạng dài) ---
    mm = pd.read_csv(TAB / "stage3_monthly_mean.csv").melt(id_vars="nam", var_name="thang", value_name="pm25")
    mm["thang"] = mm["thang"].astype(int)
    save("monthly_mean", mm.sort_values(["nam", "thang"]), "results/tables/stage3_monthly_mean.csv")

    # --- Theo giờ trong ngày ---
    h = clean_df["pm25_clean"]
    di = h.groupby(h.index.hour).mean().round(2).rename("pm25").rename_axis("gio").reset_index()
    save("diurnal", di, "data/processed/pm25_hourly_clean.csv (cột pm25_clean, trước điền thiếu)")

    # --- Bảng 2 ---
    t2 = pd.read_csv(TAB / "table2_descriptive.csv").rename(columns={"chenh_lech_%": "chenh_lech_pct"})
    t2["key"] = t2["giai_doan"] + "|" + t2["loai"] + "|" + t2["chi_so"]
    save("table2", t2, "results/tables/table2_descriptive.csv; bai_bao: Bảng 2 của bài")

    # --- Bảng 3 ---
    keep = ["model", "exp", "n_eval", "R2", "MAE", "MSE", "RMSE", "MAPE", "R2_bai", "MAE_bai", "MSE_bai", "RMSE_bai", "MAPE_bai"]
    m = round_metrics(metrics[keep])
    m["key"] = m["model"] + "|" + m["exp"]
    save("metrics", m, "results/tables/metrics_table.csv; *_bai: Bảng 3 của bài")

    # --- Huấn luyện học sâu ---
    deep = pd.read_csv(TAB / "metrics_deep.csv")[["model", "exp", "epochs_run", "best_epoch", "time_train_min"]]
    deep["key"] = deep["model"] + "|" + deep["exp"]
    save("deep_training", deep, "results/tables/metrics_deep.csv")

    # --- Seed ---
    save("seeds", round_metrics(seeds), "results/tables/seed_stability.csv")

    # --- Giờ ô nhiễm cao ---
    hp = pd.read_csv(TAB / "metrics_high_pm.csv").rename(columns={"ty_le_doan_thap_%": "ty_le_doan_thap"})
    hp["key"] = hp["model"] + "|" + hp["exp"]
    save("high_pm", hp, "results/tables/metrics_high_pm.csv")

    # --- MAPE theo tháng 2021 ---
    save("mape_month_2021", pd.read_csv(TAB / "metrics_monthly_2021.csv"), "results/tables/metrics_monthly_2021.csv")

    # --- Độ nhạy tập đánh giá ---
    sens = pd.read_csv(TAB / "metrics_eval_set_sensitivity.csv")
    sens["tap"] = sens["tap_danh_gia"].map({"a_bo_ngay_xau": "Bỏ ngày xấu (chính)",
                                            "b_moi_gio_co_so_do": "Mọi giờ có số đo",
                                            "c_moi_gio_ca_noi_suy": "Mọi giờ, kể cả nội suy"})
    sens["key"] = sens["exp"] + "|" + sens["tap_danh_gia"] + "|" + sens["model"]
    save("eval_sensitivity", round_metrics(sens).assign(R2=lambda d: d["R2"].round(3)), "results/tables/metrics_eval_set_sensitivity.csv")

    # --- AQI theo giờ ---
    aqi = pd.read_csv(TAB / "aqi_level_counts.csv").rename(columns={
        "khop_%": "khop", "du_bao_thap_hon_%": "thap_hon", "du_bao_cao_hon_%": "cao_hon"})
    aqi = aqi[aqi["so_gio_thuc_do"] > 0].copy()
    paper = {("tn1", "Tốt"): 96, ("tn2", "Tốt"): 96, ("tn1", "Trung bình"): 80, ("tn2", "Trung bình"): 80,
             ("tn1", "Kém"): 55, ("tn2", "Kém"): 55, ("tn1", "Xấu"): 63, ("tn2", "Xấu"): 28}
    aqi["khop_bai_bao"] = [paper.get((e, l)) for e, l in zip(aqi["exp"], aqi["muc"])]
    aqi["key"] = aqi["exp"] + "|" + aqi["muc"]
    save("aqi_hourly", aqi[["key", "exp", "muc", "so_gio_thuc_do", "so_gio_du_bao", "khop", "thap_hon", "cao_hon",
                            "khop_bai_bao", "ghi_chu"]].fillna(""),
         "results/tables/aqi_level_counts.csv; khop_bai_bao: số gần đúng của bài (Hình 10), theo CLAUDE.md CHECKPOINT 9")

    # --- AQI theo ngày ---
    rows = []
    for exp in ("tn1", "tn2"):
        d = pd.read_csv(TAB / f"aqi_daily_agreement_{exp}.csv", index_col=0)
        for idx, r in d.iterrows():
            if r["so_ngay_thuc_do"] > 0:
                muc = idx.replace("Thực đo: ", "")
                rows.append({"key": f"{exp}|{muc}", "exp": exp, "muc": muc, "so_ngay": int(r["so_ngay_thuc_do"]),
                             "khop": r["khop_%"], "so_ngay_khop": int(r[f"Dự báo: {muc}"])})
    save("aqi_daily", pd.DataFrame(rows), "results/tables/aqi_daily_agreement_tn1.csv, aqi_daily_agreement_tn2.csv")

    # --- Kiểm tra tháng 1 và 12/2022 ---
    ml = pd.read_csv(TAB / "aqi_monthly_levels_tn2.csv", header=[0, 1], index_col=0)
    kem = pd.DataFrame({"thang": [1, 12],
                        "kem_thuc_do": [ml.loc[1, ("thuc_do", "Kém")], ml.loc[12, ("thuc_do", "Kém")]],
                        "kem_du_bao": [ml.loc[1, ("du_bao", "Kém")], ml.loc[12, ("du_bao", "Kém")]]})
    save("kem_2022", kem, "results/tables/aqi_monthly_levels_tn2.csv")

    # --- Quyết định ---
    dec = []
    for line in (ROOT / "DECISIONS.md").read_text(encoding="utf-8").splitlines():
        if not line.startswith("| ") or line.startswith("| Ngày") or line.startswith("|---"):
            continue
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if len(cells) == 4:
            strip = lambda s: re.sub(r"\*\*|`", "", s).replace("\\|", "|")  # noqa: E731
            dec.append({"stt": len(dec) + 1, "ngay": cells[0], "giai_doan": cells[1],
                        "quyet_dinh": strip(cells[2]), "ly_do": strip(cells[3])})
    save("decisions", pd.DataFrame(dec), "DECISIONS.md")


if __name__ == "__main__":
    main()
