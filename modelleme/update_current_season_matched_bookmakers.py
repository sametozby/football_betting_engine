import io
from pathlib import Path
import pandas as pd
import requests

MASTER_FILE = "merged_master_matched_bookmakers.xlsx"
DOWNLOAD_URL = "https://www.football-data.co.uk/mmz4281/2526/all-euro-data-2025-2026.xlsx"
SEASON_TO_REPLACE = "2025-2026"

KEEP_COLS = [
    "Div", "Season", "Date", "Time", "HomeTeam", "AwayTeam",
    "FTHG", "FTAG", "FTR", "HTHG", "HTAG", "HTR",
    "HS", "AS", "HST", "AST", "HF", "AF", "HC", "AC", "HY", "AY", "HR", "AR",
    "B365H", "B365D", "B365A", "B365CH", "B365CD", "B365CA",
    "CLH", "CLD", "CLA", "CLCH", "CLCD", "CLCA",
    "LBH", "LBD", "LBA", "LBCH", "LBCD", "LBCA",
    "BVH", "BVD", "BVA", "BVCH", "BVCD", "BVCA",
    "BFEH", "BFED", "BFEA", "BFECH", "BFECD", "BFECA",
]


def clean_df(df: pd.DataFrame) -> pd.DataFrame:
    if "ï»¿Div" in df.columns and "Div" not in df.columns:
        df = df.rename(columns={"ï»¿Div": "Div"})

    df = df.drop(columns=[c for c in df.columns if str(c).startswith("Unnamed")], errors="ignore")
    df["Season"] = SEASON_TO_REPLACE

    cols = [c for c in KEEP_COLS if c in df.columns]
    df = df[cols].copy()

    for c in KEEP_COLS:
        if c not in df.columns:
            df[c] = pd.NA

    for c in ["Div", "HomeTeam", "AwayTeam"]:
        if c in df.columns:
            df[c] = df[c].astype("string").str.strip()

    df = df.dropna(subset=["Date", "HomeTeam", "AwayTeam"], how="any")
    df = df[(df["HomeTeam"].astype("string").str.strip() != "") & (df["AwayTeam"].astype("string").str.strip() != "")]

    parsed = pd.to_datetime(df["Date"], errors="coerce", dayfirst=True)
    df["Date"] = parsed.dt.strftime("%Y-%m-%d").fillna(df["Date"].astype("string"))

    return df[KEEP_COLS]


def main():
    print("======================================")
    print("Football-data 2025-2026 indiriliyor...")
    print("Kaynak:", DOWNLOAD_URL)
    print("======================================")

    resp = requests.get(DOWNLOAD_URL, timeout=60)
    if resp.status_code != 200:
        raise SystemExit(f"İndirme başarısız: {resp.status_code}")

    print("✔ Dosya indirildi")
    xls = pd.ExcelFile(io.BytesIO(resp.content))
    print("Bulunan lig sheetleri:", xls.sheet_names)

    dfs = []
    for sheet in xls.sheet_names:
        print("Sheet okunuyor:", sheet)
        df = pd.read_excel(xls, sheet_name=sheet)
        if df.empty:
            continue
        dfs.append(clean_df(df))

    if not dfs:
        raise SystemExit("Güncel sezon verisi okunamadı.")

    new_data = pd.concat(dfs, ignore_index=True)
    print("Yeni sezon satır sayısı:", len(new_data))

    master_path = Path(MASTER_FILE)
    if master_path.exists():
        print("Master dosya okunuyor:", MASTER_FILE)
        master = pd.read_excel(master_path)
    else:
        print("Master bulunamadı, yeni dosya oluşturulacak:", MASTER_FILE)
        master = pd.DataFrame(columns=KEEP_COLS)

    # Ensure all cols exist in old master too
    for c in KEEP_COLS:
        if c not in master.columns:
            master[c] = pd.NA

    print("Eski 2025-2026 sezonu siliniyor...")
    if "Season" in master.columns:
        master = master[master["Season"].astype("string") != SEASON_TO_REPLACE]

    print("Yeni sezon ekleniyor...")
    master = pd.concat([master[KEEP_COLS], new_data[KEEP_COLS]], ignore_index=True)

    # avoid duplicates inside season
    master = master.drop_duplicates(subset=["Season", "Div", "Date", "HomeTeam", "AwayTeam"], keep="last")

    print("Dosya kaydediliyor...")
    master.to_excel(master_path, index=False)

    print("======================================")
    print("✔ 2025-2026 güncellendi")
    print("✔ Master dosya başarıyla güncellendi")
    print("======================================")


if __name__ == "__main__":
    main()
