"""Giai đoạn 1: tải và ghép dữ liệu PM2.5 theo giờ của Đại sứ quán Mỹ tại TP.HCM.

Nguồn: bản lưu định dạng AirNow trên GitHub (dolekhanhdang/Air-Quality-Data-from-U.S.-Embassies).
Đầu ra:
    data/raw/HoChiMinhCity_PM2.5_<NĂM>_YTD.csv   (file gốc, không sửa)
    data/processed/pm25_hourly_raw.csv           (chuỗi theo giờ 2018–2022, cột pm25_raw)
    results/tables/stage1_valid_by_month.csv     (số giờ hợp lệ theo năm × tháng)

Chạy: python src/01_download.py [--force-download]
"""
import argparse
import sys
import urllib.request
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROC_DIR = ROOT / "data" / "processed"
TAB_DIR = ROOT / "results" / "tables"

URL_TEMPLATE = (
    "https://raw.githubusercontent.com/dolekhanhdang/Air-Quality-Data-from-U.S.-Embassies/"
    "main/Data/HoChiMinhCity/{year}/HoChiMinhCity_PM2.5_{year}_YTD.csv"
)
YEARS = range(2017, 2023)  # 2017 chỉ để lấy giờ 00:00 ngày 01/01/2018
START, END = "2018-01-01 00:00", "2022-12-31 23:00"


def download(force: bool) -> list[Path]:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    paths = []
    for year in YEARS:
        path = RAW_DIR / f"HoChiMinhCity_PM2.5_{year}_YTD.csv"
        if force or not path.exists():
            url = URL_TEMPLATE.format(year=year)
            print(f"Tải {url}")
            with urllib.request.urlopen(url, timeout=60) as resp:
                path.write_bytes(resp.read())
        print(f"  {path.name}: {path.stat().st_size:,} byte")
        paths.append(path)
    return paths


def load_and_merge(paths: list[Path]) -> pd.DataFrame:
    frames = []
    for path in paths:
        df = pd.read_csv(path)
        df["timestamp"] = pd.to_datetime(df["Date (LT)"], format="%Y-%m-%d %I:%M %p")
        df["source_file"] = path.name
        frames.append(df)
    df = pd.concat(frames, ignore_index=True)
    print(f"\nTổng số dòng đọc được (6 file): {len(df):,}")

    n_dup = df["timestamp"].duplicated(keep=False).sum()
    print(f"Số dòng có thời gian bị trùng (tính cả bản gốc): {n_dup}")
    df = df.sort_values("timestamp", kind="stable").drop_duplicates("timestamp", keep="first")
    return df.set_index("timestamp").loc[START:END]


def to_hourly(df: pd.DataFrame) -> pd.Series:
    raw = pd.to_numeric(df["Raw Conc."], errors="coerce")
    # Giá trị 0 coi là thiếu (người duyệt quyết định 22/12/2026): bài báo có min theo giờ = 1,00 mọi năm
    valid = (df["QC Name"] == "Valid") & (raw > 0)
    s = raw.where(valid).rename("pm25_raw")
    s = s.asfreq("h")  # thêm các giờ không có dòng nào thành NaN
    return s


def report(s: pd.Series) -> None:
    n_total = len(s)
    n_valid = int(s.notna().sum())
    print("\n=== Kết quả Giai đoạn 1 ===")
    print(f"Khoảng thời gian : {s.index.min()} → {s.index.max()}")
    print(f"Tổng số giờ      : {n_total:,}   (đối chiếu: 43.824)")
    print(f"Số giờ hợp lệ    : {n_valid:,}   (đối chiếu hướng dẫn với quy tắc ≥ 0: 40.878; với > 0 dự kiến 40.822)")
    print(f"Tỷ lệ thiếu      : {100 * (1 - n_valid / n_total):.2f}%   (đối chiếu: 6,72%)")

    print("\nTheo năm (trung bình theo giờ trước khi lọc ngoại lai):")
    by_year = s.groupby(s.index.year).agg(
        so_gio="size", hop_le="count", trung_binh="mean")
    by_year["ty_le_thieu_%"] = 100 * (1 - by_year["hop_le"] / by_year["so_gio"])
    print(by_year.round(2).to_string())
    print("Đối chiếu trung bình: 2018: 26,40; 2019: 25,86; 2020: 23,10; 2021: 22,09; 2022: 23,52")

    grp = s.groupby([s.index.year, s.index.month])
    by_month = pd.DataFrame({"so_gio": grp.size(), "hop_le": grp.count()})
    by_month.index.names = ["nam", "thang"]
    by_month["ty_le_thieu_%"] = (100 * (1 - by_month["hop_le"] / by_month["so_gio"])).round(2)
    TAB_DIR.mkdir(parents=True, exist_ok=True)
    by_month.to_csv(TAB_DIR / "stage1_valid_by_month.csv")

    print("\nSố giờ hợp lệ theo năm × tháng:")
    print(by_month["hop_le"].unstack("thang").to_string())
    print("\nTỷ lệ thiếu (%) theo năm × tháng:")
    print(by_month["ty_le_thieu_%"].unstack("thang").to_string())

    bad = by_month[by_month["ty_le_thieu_%"] > 10]
    print(f"\nCác tháng thiếu > 10%: {len(bad)}")
    print(bad.to_string())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force-download", action="store_true")
    args = ap.parse_args()

    paths = download(args.force_download)
    df = load_and_merge(paths)
    print(f"Giá trị QC Name trong đoạn 2018–2022: {df['QC Name'].value_counts().to_dict()}")
    s = to_hourly(df)

    PROC_DIR.mkdir(parents=True, exist_ok=True)
    s.to_frame().to_csv(PROC_DIR / "pm25_hourly_raw.csv", index_label="timestamp")
    report(s)


if __name__ == "__main__":
    main()
