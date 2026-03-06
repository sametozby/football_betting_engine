from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Iterable, List

import pandas as pd

# İstatistikler kalsın + sadece Bet365 closing 1X2 kalsın
KEEP_COLS = [
    "Div", "Season", "Date", "Time", "HomeTeam", "AwayTeam",
    "FTHG", "FTAG", "FTR", "HTHG", "HTAG", "HTR",
    "HS", "AS", "HST", "AST",
    "HF", "AF", "HC", "AC", "HY", "AY", "HR", "AR",
    "B365CH", "B365CD", "B365CA",
]

RENAME_MAP = {
    "ï»¿Div": "Div",
}

DATE_COLS = ["Date"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Excel/CSV dosyalarını birleştirir; istatistikleri korur, sadece Bet365 closing 1X2 oranlarını bırakır."
    )
    parser.add_argument(
        "input_path",
        help="Tek bir dosya veya içinde birden fazla dosya olan klasör",
    )
    parser.add_argument(
        "--output",
        default="merged_b365_closing.xlsx",
        help="Çıktı Excel dosyası adı (varsayılan: merged_b365_closing.xlsx)",
    )
    parser.add_argument(
        "--csv-output",
        default="merged_b365_closing.csv",
        help="Çıktı CSV dosyası adı (varsayılan: merged_b365_closing.csv)",
    )
    parser.add_argument(
        "--drop-duplicates",
        action="store_true",
        help="Aynı Div+Date+HomeTeam+AwayTeam kayıtlarında sonuncuyu bırakır",
    )
    return parser.parse_args()


def discover_files(input_path: Path) -> List[Path]:
    if input_path.is_file():
        return [input_path]

    exts = {".xlsx", ".xls", ".csv"}
    files = sorted([p for p in input_path.rglob("*") if p.suffix.lower() in exts])
    if not files:
        raise FileNotFoundError(f"İşlenecek dosya bulunamadı: {input_path}")
    return files


def infer_season_from_name(path: Path) -> str | None:
    text = path.stem
    patterns = [
        r"(20\d{2})[-_](20\d{2})",
        r"(20\d{2})\s*[-/]\s*(20\d{2})",
        r"(20\d{2})(20\d{2})",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return f"{match.group(1)}-{match.group(2)}"
    return None


def clean_dataframe(df: pd.DataFrame, source_file: Path, sheet_name: str | None = None) -> pd.DataFrame:
    df = df.copy()
    df.rename(columns=RENAME_MAP, inplace=True)

    # Tamamen boş satırları at
    df.dropna(how="all", inplace=True)

    # Bazı dosyalarda boşluklu takım isimleri gelebilir
    for col in ["HomeTeam", "AwayTeam", "Div"]:
        if col in df.columns:
            df[col] = df[col].astype("string").str.strip()

    # Temel satır temizliği
    base_cols = [c for c in ["Date", "HomeTeam", "AwayTeam"] if c in df.columns]
    if base_cols:
        df = df.dropna(subset=base_cols, how="all")

    # Tarih düzelt
    if "Date" in df.columns:
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce", dayfirst=True)

    # Sezon yoksa dosya isminden üret
    if "Season" not in df.columns:
        season = infer_season_from_name(source_file)
        df["Season"] = season

    # Kaynak bilgisi istersen dursun diye içte tutmuyoruz; gerekirse eklenebilir
    keep_present = [c for c in KEEP_COLS if c in df.columns]
    cleaned = df[keep_present].copy()

    # Sayısal kolonları temizle
    numeric_cols = [
        "FTHG", "FTAG", "HTHG", "HTAG", "HS", "AS", "HST", "AST",
        "HF", "AF", "HC", "AC", "HY", "AY", "HR", "AR",
        "B365CH", "B365CD", "B365CA",
    ]
    for col in numeric_cols:
        if col in cleaned.columns:
            cleaned[col] = pd.to_numeric(cleaned[col], errors="coerce")

    # Sheet adı lig koduysa Div boş olan yerlere yaz
    if sheet_name and "Div" in cleaned.columns:
        cleaned["Div"] = cleaned["Div"].fillna(sheet_name)

    return cleaned


def read_excel_all_sheets(path: Path) -> Iterable[pd.DataFrame]:
    xls = pd.ExcelFile(path)
    for sheet_name in xls.sheet_names:
        df = pd.read_excel(path, sheet_name=sheet_name)
        yield clean_dataframe(df, source_file=path, sheet_name=sheet_name)


def read_csv_file(path: Path) -> Iterable[pd.DataFrame]:
    df = pd.read_csv(path)
    yield clean_dataframe(df, source_file=path)


def load_frames(files: List[Path]) -> List[pd.DataFrame]:
    frames: List[pd.DataFrame] = []
    for path in files:
        suffix = path.suffix.lower()
        if suffix in {".xlsx", ".xls"}:
            frames.extend(read_excel_all_sheets(path))
        elif suffix == ".csv":
            frames.extend(read_csv_file(path))
    frames = [f for f in frames if not f.empty]
    if not frames:
        raise ValueError("Hiç veri okunamadı. Dosya yapısını kontrol et.")
    return frames


def finalize(df: pd.DataFrame, drop_duplicates: bool) -> pd.DataFrame:
    # Tüm beklenen kolonlar olsun; yoksa boş ekle
    for col in KEEP_COLS:
        if col not in df.columns:
            df[col] = pd.NA

    df = df[KEEP_COLS].copy()

    if drop_duplicates:
        subset = [c for c in ["Div", "Date", "HomeTeam", "AwayTeam"] if c in df.columns]
        if subset:
            df = df.drop_duplicates(subset=subset, keep="last")

    if "Date" in df.columns:
        df = df.sort_values(by=[c for c in ["Date", "Time", "Div", "HomeTeam"] if c in df.columns], kind="stable")

    # Excel çıktısında okunaklı olsun
    if "Date" in df.columns:
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce").dt.date

    return df.reset_index(drop=True)


def save_outputs(df: pd.DataFrame, output_xlsx: Path, output_csv: Path) -> None:
    with pd.ExcelWriter(output_xlsx, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="DATA", index=False)

        ws = writer.book["DATA"]
        ws.freeze_panes = "A2"
        for idx, col in enumerate(df.columns, start=1):
            max_len = max(len(str(col)), *(len(str(v)) for v in df[col].head(300).fillna("")))
            ws.column_dimensions[chr(64 + idx) if idx <= 26 else ws.cell(1, idx).column_letter].width = min(max(max_len + 2, 10), 20)

    df.to_csv(output_csv, index=False, encoding="utf-8-sig")


def main() -> None:
    args = parse_args()
    input_path = Path(args.input_path).expanduser().resolve()
    output_xlsx = Path(args.output).expanduser().resolve()
    output_csv = Path(args.csv_output).expanduser().resolve()

    files = discover_files(input_path)
    frames = load_frames(files)
    merged = pd.concat(frames, ignore_index=True, sort=False)
    result = finalize(merged, drop_duplicates=args.drop_duplicates)
    save_outputs(result, output_xlsx, output_csv)

    print("Tamamlandı")
    print(f"Okunan dosya sayısı: {len(files)}")
    print(f"Toplam satır: {len(result):,}")
    print(f"Excel çıktı: {output_xlsx}")
    print(f"CSV çıktı:   {output_csv}")


if __name__ == "__main__":
    main()
