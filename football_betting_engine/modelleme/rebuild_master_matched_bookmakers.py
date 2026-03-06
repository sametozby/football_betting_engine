import argparse
import re
from pathlib import Path
import pandas as pd

KEEP_COLS = [
    # base
    "Div", "Season", "Date", "Time", "HomeTeam", "AwayTeam",
    # results
    "FTHG", "FTAG", "FTR", "HTHG", "HTAG", "HTR",
    # stats
    "HS", "AS", "HST", "AST", "HF", "AF", "HC", "AC", "HY", "AY", "HR", "AR",
    # B365 open/close
    "B365H", "B365D", "B365A", "B365CH", "B365CD", "B365CA",
    # Coral open/close
    "CLH", "CLD", "CLA", "CLCH", "CLCD", "CLCA",
    # Ladbrokes open/close
    "LBH", "LBD", "LBA", "LBCH", "LBCD", "LBCA",
    # BetVictor open/close
    "BVH", "BVD", "BVA", "BVCH", "BVCD", "BVCA",
    # Betfair Exchange open/close
    "BFEH", "BFED", "BFEA", "BFECH", "BFECD", "BFECA",
]

OUTPUT_NAME = "merged_master_matched_bookmakers.xlsx"


def infer_season_from_name(name: str) -> str | None:
    m = re.search(r"(20\d{2})[-_ ]?(20\d{2})", name)
    if m:
        return f"{m.group(1)}-{m.group(2)}"
    m = re.search(r"/(\d{2})(\d{2})/", name)
    if m:
        return f"20{m.group(1)}-20{m.group(2)}"
    return None


def clean_one_df(df: pd.DataFrame, season_hint: str | None = None) -> pd.DataFrame:
    if "ï»¿Div" in df.columns and "Div" not in df.columns:
        df = df.rename(columns={"ï»¿Div": "Div"})

    # Drop unnamed junk
    df = df.drop(columns=[c for c in df.columns if str(c).startswith("Unnamed")], errors="ignore")

    if "Season" not in df.columns:
        df["Season"] = season_hint
    else:
        df["Season"] = df["Season"].fillna(season_hint)

    # Keep only target columns that exist
    cols = [c for c in KEEP_COLS if c in df.columns]
    df = df[cols].copy()

    # Ensure all expected columns exist
    for c in KEEP_COLS:
        if c not in df.columns:
            df[c] = pd.NA

    # Basic cleaning
    for c in ["Div", "HomeTeam", "AwayTeam"]:
        if c in df.columns:
            df[c] = df[c].astype("string").str.strip()

    # Remove blank rows
    df = df.dropna(subset=["Date", "HomeTeam", "AwayTeam"], how="any")
    df = df[(df["HomeTeam"].astype("string").str.strip() != "") & (df["AwayTeam"].astype("string").str.strip() != "")]

    # Normalize date/time lightly
    if "Date" in df.columns:
        parsed = pd.to_datetime(df["Date"], errors="coerce", dayfirst=True)
        df["Date"] = parsed.dt.strftime("%Y-%m-%d").fillna(df["Date"].astype("string"))

    # Order columns
    df = df[KEEP_COLS]
    return df


def load_file(path: Path) -> list[pd.DataFrame]:
    season_hint = infer_season_from_name(path.name)
    dfs: list[pd.DataFrame] = []

    if path.suffix.lower() == ".csv":
        df = pd.read_csv(path)
        dfs.append(clean_one_df(df, season_hint))
        return dfs

    # Excel: all sheets
    xls = pd.ExcelFile(path)
    for sheet in xls.sheet_names:
        df = pd.read_excel(xls, sheet_name=sheet)
        # Skip empty sheets
        if df.empty:
            continue
        dfs.append(clean_one_df(df, season_hint))
    return dfs


def main():
    parser = argparse.ArgumentParser(description="Rebuild master with matched bookmakers kept in history.")
    parser.add_argument("input_path", help="Folder containing season files, or a single file")
    parser.add_argument("--output", default=OUTPUT_NAME, help="Output xlsx path")
    parser.add_argument("--drop-duplicates", action="store_true", help="Drop duplicate rows by Season/Div/Date/HomeTeam/AwayTeam")
    args = parser.parse_args()

    input_path = Path(args.input_path)
    files: list[Path]
    if input_path.is_dir():
        files = sorted([p for p in input_path.iterdir() if p.suffix.lower() in {".xlsx", ".xls", ".csv"}])
    else:
        files = [input_path]

    if not files:
        raise SystemExit("İşlenecek dosya bulunamadı.")

    all_dfs: list[pd.DataFrame] = []
    print("===================================")
    print("Master rebuild başlıyor")
    print("===================================")

    for f in files:
        print(f"Okunuyor: {f.name}")
        try:
            dfs = load_file(f)
            all_dfs.extend(dfs)
            print(f"  -> {len(dfs)} tablo eklendi")
        except Exception as e:
            print(f"  ! Hata: {e}")

    if not all_dfs:
        raise SystemExit("Hiç veri okunamadı.")

    merged = pd.concat(all_dfs, ignore_index=True)

    if args.drop_duplicates:
        merged = merged.drop_duplicates(subset=["Season", "Div", "Date", "HomeTeam", "AwayTeam"], keep="last")

    output = Path(args.output)
    merged.to_excel(output, index=False)

    print("===================================")
    print(f"✔ Kaydedildi: {output}")
    print(f"Toplam satır: {len(merged)}")
    print("===================================")


if __name__ == "__main__":
    main()
