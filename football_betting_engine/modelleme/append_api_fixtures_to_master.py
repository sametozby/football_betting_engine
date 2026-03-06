import pandas as pd
from pathlib import Path

MASTER_FILE = "merged_master_matched_bookmakers.xlsx"
ODDS_ARCHIVE_FILE = "odds_archive.xlsx"
OUTPUT_FILE = MASTER_FILE  # master dosyanın üstüne yazar

MASTER_COLS = [
    "Div", "Season", "Date", "Time", "HomeTeam", "AwayTeam",
    "FTHG", "FTAG", "FTR", "HTHG", "HTAG", "HTR",
    "HS", "AS", "HST", "AST", "HF", "AF", "HC", "AC", "HY", "AY", "HR", "AR",
    "B365H", "B365D", "B365A", "B365CH", "B365CD", "B365CA",
    "CLH", "CLD", "CLA", "CLCH", "CLCD", "CLCA",
    "LBH", "LBD", "LBA", "LBCH", "LBCD", "LBCA",
    "BVH", "BVD", "BVA", "BVCH", "BVCD", "BVCA",
    "BFEH", "BFED", "BFEA", "BFECH", "BFECD", "BFECA",
]


def infer_season(dt: pd.Timestamp) -> str:
    # July cutoff: Jul-Dec => current year-next year, Jan-Jun => previous year-current year
    if pd.isna(dt):
        return ""
    if dt.month >= 7:
        return f"{dt.year}-{dt.year + 1}"
    return f"{dt.year - 1}-{dt.year}"


def main():
    print("===================================")
    print("API fixtures master dosyaya ekleniyor")
    print("===================================")

    if not Path(MASTER_FILE).exists():
        raise SystemExit(f"Master dosya bulunamadı: {MASTER_FILE}")
    if not Path(ODDS_ARCHIVE_FILE).exists():
        raise SystemExit(f"Odds archive bulunamadı: {ODDS_ARCHIVE_FILE}")

    master = pd.read_excel(MASTER_FILE)
    odds = pd.read_excel(ODDS_ARCHIVE_FILE)

    # ensure columns exist in master
    for c in MASTER_COLS:
        if c not in master.columns:
            master[c] = pd.NA

    required = ["Div", "MatchDate", "HomeTeam", "AwayTeam"]
    for c in required:
        if c not in odds.columns:
            raise SystemExit(f"Odds archive içinde gerekli kolon yok: {c}")

    # latest snapshot per match
    if "ArchiveDateTime" in odds.columns:
        odds["ArchiveDateTime"] = pd.to_datetime(odds["ArchiveDateTime"], errors="coerce")
        odds = odds.sort_values("ArchiveDateTime")
        odds = odds.drop_duplicates(subset=["Div", "MatchDate", "HomeTeam", "AwayTeam"], keep="last")

    odds["MatchDateParsed"] = pd.to_datetime(odds["MatchDate"], errors="coerce", utc=True)
    odds["Date"] = odds["MatchDateParsed"].dt.strftime("%Y-%m-%d")
    odds["Time"] = odds["MatchDateParsed"].dt.strftime("%H:%M")
    odds["Season"] = odds["MatchDateParsed"].apply(infer_season)

    # Build master-shaped rows
    rows = []
    for _, r in odds.iterrows():
        row = {c: pd.NA for c in MASTER_COLS}
        row["Div"] = r.get("Div")
        row["Season"] = r.get("Season")
        row["Date"] = r.get("Date")
        row["Time"] = r.get("Time")
        row["HomeTeam"] = r.get("HomeTeam")
        row["AwayTeam"] = r.get("AwayTeam")

        # current API odds -> opening side columns only
        for c in ["CLH", "CLD", "CLA", "LBH", "LBD", "LBA", "BVH", "BVD", "BVA", "BFEH", "BFED", "BFEA"]:
            if c in odds.columns:
                row[c] = r.get(c)

        rows.append(row)

    api_rows = pd.DataFrame(rows, columns=MASTER_COLS)

    # remove existing unplayed/upcoming rows for same keys, then append fresh API set
    keys = ["Div", "Date", "HomeTeam", "AwayTeam"]
    for c in keys:
        master[c] = master[c].astype("string")
        api_rows[c] = api_rows[c].astype("string")

    master_key = master[keys].astype(str).agg("|".join, axis=1)
    api_keys = set(api_rows[keys].astype(str).agg("|".join, axis=1).tolist())

    # only remove rows for same fixtures if they are unplayed (no FTHG/FTAG)
    unplayed_mask = master["FTHG"].isna() & master["FTAG"].isna()
    remove_mask = unplayed_mask & master_key.isin(api_keys)
    removed = int(remove_mask.sum())
    master = master.loc[~remove_mask].copy()

    # avoid duplicates against played history too
    existing_keys = set(master[keys].astype(str).agg("|".join, axis=1).tolist())
    api_rows = api_rows[~api_rows[keys].astype(str).agg("|".join, axis=1).isin(existing_keys)].copy()

    final_df = pd.concat([master[MASTER_COLS], api_rows[MASTER_COLS]], ignore_index=True)
    final_df.to_excel(OUTPUT_FILE, index=False)

    print(f"Eski upcoming kayıt silindi: {removed}")
    print(f"Yeni API fixture eklendi: {len(api_rows)}")
    print(f"Kaydedildi: {OUTPUT_FILE}")
    print("===================================")


if __name__ == "__main__":
    main()
