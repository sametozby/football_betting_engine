
import pandas as pd
from pathlib import Path
from difflib import get_close_matches
import re
import unicodedata

MASTER_FILE = "merged_master_matched_bookmakers.xlsx"
ARCHIVE_FILE = "odds_archive.xlsx"
TEAM_MAP_FILE = "team_name_map.xlsx"
OUTPUT_FILE = MASTER_FILE  # same file üzerine yazar
FUZZY_CUTOFF = 0.88

ODDS_COLS = [
    "CLH", "CLD", "CLA",
    "LBH", "LBD", "LBA",
    "BVH", "BVD", "BVA",
    "BFEH", "BFED", "BFEA",
]

BASE_COLS = [
    "Div", "Date", "Time", "HomeTeam", "AwayTeam",
    "FTHG", "FTAG", "FTR", "HTHG", "HTAG", "HTR",
    "HS", "AS", "HST", "AST", "HF", "AF", "HC", "AC",
    "HY", "AY", "HR", "AR",
    "B365H", "B365D", "B365A",
    "CLH", "CLD", "CLA",
    "LBH", "LBD", "LBA",
    "BVH", "BVD", "BVA",
    "BFEH", "BFED", "BFEA",
    "B365CH", "B365CD", "B365CA",
    "CLCH", "CLCD", "CLCA",
    "LBCH", "LBCD", "LBCA",
    "BVCH", "BVCD", "BVCA",
    "BFECH", "BFECD", "BFECA",
    # yardımcı kolonlar (varsa)
    "Season", "ArchiveDateTime", "SportKey", "RegionUsed", "EventId",
    "OddsFound", "DataSource",
]

def norm_text(x: str) -> str:
    if pd.isna(x):
        return ""
    x = str(x).strip()
    x = unicodedata.normalize("NFKD", x)
    x = x.encode("ascii", "ignore").decode("ascii")
    x = x.lower()
    x = x.replace("&", " and ")
    x = re.sub(r"[\.\-_/']", " ", x)
    replacements = {
        " fc ": " ",
        " cf ": " ",
        " sc ": " ",
        " afc ": " ",
        " 04 ": " ",
        " utd ": " united ",
        "utd": "united",
        " st ": " saint ",
    }
    x = f" {x} "
    for a, b in replacements.items():
        x = x.replace(a, b)
    x = re.sub(r"\s+", " ", x).strip()
    return x

def load_team_map():
    if not Path(TEAM_MAP_FILE).exists():
        print(f"UYARI: {TEAM_MAP_FILE} bulunamadı. Sadece normalize + fuzzy match kullanılacak.")
        return {}
    try:
        tm = pd.read_excel(TEAM_MAP_FILE)
        required = {"SourceTeam", "MappedTeam"}
        if not required.issubset(tm.columns):
            print(f"UYARI: {TEAM_MAP_FILE} içinde SourceTeam / MappedTeam kolonları yok. Harita kullanılmayacak.")
            return {}
        mapping = {}
        for _, r in tm.iterrows():
            src = str(r["SourceTeam"]).strip() if pd.notna(r["SourceTeam"]) else ""
            dst = str(r["MappedTeam"]).strip() if pd.notna(r["MappedTeam"]) else ""
            if src and dst:
                mapping[src] = dst
                mapping[norm_text(src)] = dst
        print(f"Team map yüklendi: {len(mapping)} kayıt")
        return mapping
    except Exception as e:
        print(f"UYARI: team map okunamadı: {e}")
        return {}

def ensure_master_columns(df: pd.DataFrame) -> pd.DataFrame:
    for c in BASE_COLS:
        if c not in df.columns:
            df[c] = None
    ordered = [c for c in BASE_COLS if c in df.columns] + [c for c in df.columns if c not in BASE_COLS]
    return df[ordered]

def build_team_lookup(master: pd.DataFrame):
    teams = set()
    if "HomeTeam" in master.columns:
        teams.update(master["HomeTeam"].dropna().astype(str).str.strip().tolist())
    if "AwayTeam" in master.columns:
        teams.update(master["AwayTeam"].dropna().astype(str).str.strip().tolist())
    teams = sorted(t for t in teams if t)
    norm_to_team = {}
    for t in teams:
        norm_to_team.setdefault(norm_text(t), t)
    return teams, norm_to_team

def map_team_name(name: str, team_map: dict, norm_to_team: dict, all_teams: list):
    if pd.isna(name):
        return name, "empty"
    raw = str(name).strip()
    if not raw:
        return raw, "empty"

    # 1) manuel harita
    if raw in team_map:
        return team_map[raw], "manual"
    n = norm_text(raw)
    if n in team_map:
        return team_map[n], "manual_norm"

    # 2) normalize exact
    if n in norm_to_team:
        return norm_to_team[n], "norm_exact"

    # 3) fuzzy
    candidates = get_close_matches(n, list(norm_to_team.keys()), n=1, cutoff=FUZZY_CUTOFF)
    if candidates:
        return norm_to_team[candidates[0]], "fuzzy"

    # 4) bulunamadı
    return raw, "unmatched"

def convert_archive_to_master_rows(archive: pd.DataFrame, team_map: dict, norm_to_team: dict, all_teams: list):
    rows = []
    logs = []

    latest = archive.copy()
    if "ArchiveDateTime" in latest.columns:
        latest["ArchiveDateTime"] = pd.to_datetime(latest["ArchiveDateTime"], errors="coerce")
        latest = latest.sort_values("ArchiveDateTime")
        # aynı event için en son snapshot
        dedupe_cols = [c for c in ["EventId", "Div", "HomeTeam", "AwayTeam"] if c in latest.columns]
        if dedupe_cols:
            latest = latest.drop_duplicates(subset=dedupe_cols, keep="last")

    for _, r in latest.iterrows():
        home_raw = r.get("HomeTeam")
        away_raw = r.get("AwayTeam")

        home_mapped, home_method = map_team_name(home_raw, team_map, norm_to_team, all_teams)
        away_mapped, away_method = map_team_name(away_raw, team_map, norm_to_team, all_teams)

        out = {c: None for c in BASE_COLS}
        out["Div"] = r.get("Div")
        out["Date"] = r.get("MatchDate") if "MatchDate" in r else r.get("Date")
        out["Time"] = None
        out["HomeTeam"] = home_mapped
        out["AwayTeam"] = away_mapped
        out["ArchiveDateTime"] = r.get("ArchiveDateTime")
        out["SportKey"] = r.get("SportKey")
        out["RegionUsed"] = r.get("RegionUsed")
        out["EventId"] = r.get("EventId")
        out["OddsFound"] = r.get("OddsFound")
        out["DataSource"] = "OddsAPI"

        # opening tarafına API oddslarını yaz
        for c in ODDS_COLS:
            if c in r.index:
                out[c] = r.get(c)

        rows.append(out)
        logs.append({
            "Div": r.get("Div"),
            "HomeTeam_API": home_raw,
            "AwayTeam_API": away_raw,
            "HomeTeam_Mapped": home_mapped,
            "AwayTeam_Mapped": away_mapped,
            "HomeMapMethod": home_method,
            "AwayMapMethod": away_method,
            "EventId": r.get("EventId"),
        })

    return pd.DataFrame(rows), pd.DataFrame(logs)

def append_to_master():
    if not Path(MASTER_FILE).exists():
        raise FileNotFoundError(f"{MASTER_FILE} bulunamadı")
    if not Path(ARCHIVE_FILE).exists():
        raise FileNotFoundError(f"{ARCHIVE_FILE} bulunamadı")

    print("Master okunuyor...")
    master = pd.read_excel(MASTER_FILE)
    master = ensure_master_columns(master)

    print("Odds archive okunuyor...")
    archive = pd.read_excel(ARCHIVE_FILE)

    print("Team map yükleniyor...")
    team_map = load_team_map()

    print("Master takım havuzu hazırlanıyor...")
    all_teams, norm_to_team = build_team_lookup(master)

    print("Archive -> master format dönüşümü yapılıyor...")
    upcoming_rows, map_log = convert_archive_to_master_rows(archive, team_map, norm_to_team, all_teams)

    # eşleşemeyenleri raporla
    unmatched = map_log[
        (map_log["HomeMapMethod"] == "unmatched") |
        (map_log["AwayMapMethod"] == "unmatched")
    ].copy()
    unmatched_file = "append_unmatched_teams.xlsx"
    maplog_file = "append_team_mapping_log.xlsx"
    map_log.to_excel(maplog_file, index=False)
    unmatched.to_excel(unmatched_file, index=False)
    print(f"Mapping log yazıldı: {maplog_file}")
    print(f"Eşleşmeyen takımlar yazıldı: {unmatched_file}")

    # existing upcoming / unplayed duplicate temizliği
    master["__date_str"] = master["Date"].astype(str)
    upcoming_rows["__date_str"] = upcoming_rows["Date"].astype(str)

    def is_unplayed(df):
        cols = [c for c in ["FTHG", "FTAG"] if c in df.columns]
        if not cols:
            return pd.Series([True] * len(df), index=df.index)
        return df["FTHG"].isna() & df["FTAG"].isna()

    master_unplayed_mask = is_unplayed(master)

    if {"Div", "HomeTeam", "AwayTeam", "__date_str"}.issubset(master.columns) and {"Div", "HomeTeam", "AwayTeam", "__date_str"}.issubset(upcoming_rows.columns):
        key_cols = ["Div", "HomeTeam", "AwayTeam", "__date_str"]
        existing_keys = set(tuple(x) for x in upcoming_rows[key_cols].fillna("").itertuples(index=False, name=None))
        master_keys = master[key_cols].fillna("")
        drop_mask = master_unplayed_mask & master_keys.apply(tuple, axis=1).isin(existing_keys)
        removed = int(drop_mask.sum())
        if removed:
            print(f"Master içinden eski upcoming/unplayed satır silindi: {removed}")
        master = master.loc[~drop_mask].copy()

    master = master.drop(columns=["__date_str"], errors="ignore")
    upcoming_rows = upcoming_rows.drop(columns=["__date_str"], errors="ignore")

    combined = pd.concat([master, upcoming_rows], ignore_index=True)
    combined = ensure_master_columns(combined)

    combined.to_excel(OUTPUT_FILE, index=False)
    print(f"Master güncellendi: {OUTPUT_FILE}")
    print(f"Eklenen upcoming satır: {len(upcoming_rows)}")

if __name__ == "__main__":
    append_to_master()
