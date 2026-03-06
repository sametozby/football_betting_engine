import pandas as pd
from pathlib import Path
from difflib import get_close_matches
import re
import unicodedata

MASTER_FILE = "merged_master_matched_bookmakers.xlsx"
ODDS_FILE = "odds_archive.xlsx"
TEAM_MAP_FILE = "team_name_map.xlsx"

OUT_MASTER_FILE = "merged_master_matched_bookmakers.xlsx"
MAP_LOG_FILE = "append_team_mapping_log.xlsx"
UNMATCHED_FILE = "append_unmatched_teams.xlsx"


def normalize_name(name: str) -> str:
    if pd.isna(name):
        return ""
    s = str(name).strip().lower()
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    s = s.replace("&", " and ")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    tokens = [t for t in s.split() if t not in {
        "fc", "cf", "sc", "ac", "afc", "club", "de", "the"
    }]
    return " ".join(tokens).strip()


def load_team_map():
    if not Path(TEAM_MAP_FILE).exists():
        return {}
    try:
        df = pd.read_excel(TEAM_MAP_FILE)
        if "SourceTeam" not in df.columns or "MappedTeam" not in df.columns:
            return {}
        df = df.dropna(subset=["SourceTeam", "MappedTeam"])
        return {str(s).strip(): str(m).strip() for s, m in zip(df["SourceTeam"], df["MappedTeam"])}
    except Exception:
        return {}


def build_master_team_index(master: pd.DataFrame):
    teams = pd.unique(pd.concat([
        master["HomeTeam"].dropna().astype(str),
        master["AwayTeam"].dropna().astype(str)
    ], ignore_index=True))
    norm_to_master = {}
    for t in teams:
        n = normalize_name(t)
        if n and n not in norm_to_master:
            norm_to_master[n] = t
    return list(teams), norm_to_master


def map_team_name(name, manual_map, master_teams, norm_to_master):
    original = str(name).strip()

    # 1) manual exact
    if original in manual_map:
        return manual_map[original], "manual_exact", 1.0

    # 2) manual normalized
    n = normalize_name(original)
    for src, dst in manual_map.items():
        if normalize_name(src) == n:
            return dst, "manual_normalized", 1.0

    # 3) direct normalized master match
    if n in norm_to_master:
        return norm_to_master[n], "normalized_master", 1.0

    # 4) fuzzy on normalized master names
    norm_master_names = list(norm_to_master.keys())
    matches = get_close_matches(n, norm_master_names, n=1, cutoff=0.84)
    if matches:
        chosen_norm = matches[0]
        return norm_to_master[chosen_norm], "fuzzy_master", 0.84

    return original, "unmatched", 0.0


def pick_latest_snapshot(odds: pd.DataFrame):
    odds = odds.copy()
    odds["ArchiveDateTime"] = pd.to_datetime(odds["ArchiveDateTime"], errors="coerce")
    latest = odds["ArchiveDateTime"].max()
    snap = odds[odds["ArchiveDateTime"] == latest].copy()
    return latest, snap


def ensure_master_columns(master: pd.DataFrame):
    needed = [
        "Div", "Date", "Time", "HomeTeam", "AwayTeam",
        "FTHG", "FTAG", "FTR", "HTHG", "HTAG", "HTR",
        "HS", "AS", "HST", "AST", "HF", "AF", "HC", "AC", "HY", "AY", "HR", "AR",
        "B365H", "B365D", "B365A", "B365CH", "B365CD", "B365CA",
        "CLH", "CLD", "CLA", "CLCH", "CLCD", "CLCA",
        "LBH", "LBD", "LBA", "LBCH", "LBCD", "LBCA",
        "BVH", "BVD", "BVA", "BVCH", "BVCD", "BVCA",
        "BFEH", "BFED", "BFEA", "BFECH", "BFECD", "BFECA",
    ]
    for c in needed:
        if c not in master.columns:
            master[c] = pd.NA
    return master


def split_datetime_parts(val):
    ts = pd.to_datetime(val, errors="coerce", utc=True)
    if pd.isna(ts):
        return pd.NA, pd.NA
    ts = ts.tz_convert(None)
    return ts.strftime("%Y-%m-%d"), ts.strftime("%H:%M:%S")


def build_upcoming_rows(snapshot: pd.DataFrame, manual_map, master_teams, norm_to_master):
    mapping_logs = []
    unmatched_logs = []
    rows = []

    for _, r in snapshot.iterrows():
        home_raw = str(r.get("HomeTeam", "")).strip()
        away_raw = str(r.get("AwayTeam", "")).strip()

        home_mapped, home_method, home_score = map_team_name(home_raw, manual_map, master_teams, norm_to_master)
        away_mapped, away_method, away_score = map_team_name(away_raw, manual_map, master_teams, norm_to_master)

        mapping_logs.append({
            "Div": r.get("Div"),
            "HomeSource": home_raw,
            "HomeMapped": home_mapped,
            "HomeMethod": home_method,
            "HomeScore": home_score,
            "AwaySource": away_raw,
            "AwayMapped": away_mapped,
            "AwayMethod": away_method,
            "AwayScore": away_score,
            "EventId": r.get("EventId"),
        })

        if home_method == "unmatched":
            unmatched_logs.append({
                "Div": r.get("Div"),
                "SourceTeam": home_raw,
                "Side": "Home",
                "EventId": r.get("EventId"),
            })
        if away_method == "unmatched":
            unmatched_logs.append({
                "Div": r.get("Div"),
                "SourceTeam": away_raw,
                "Side": "Away",
                "EventId": r.get("EventId"),
            })

        date_part, time_part = split_datetime_parts(r.get("MatchDate"))

        row = {
            "Div": r.get("Div"),
            "Date": date_part,
            "Time": time_part,
            "HomeTeam": home_mapped,
            "AwayTeam": away_mapped,
            "FTHG": pd.NA, "FTAG": pd.NA, "FTR": pd.NA,
            "HTHG": pd.NA, "HTAG": pd.NA, "HTR": pd.NA,
            "HS": pd.NA, "AS": pd.NA, "HST": pd.NA, "AST": pd.NA,
            "HF": pd.NA, "AF": pd.NA, "HC": pd.NA, "AC": pd.NA, "HY": pd.NA, "AY": pd.NA, "HR": pd.NA, "AR": pd.NA,
            "CLH": r.get("CLH"), "CLD": r.get("CLD"), "CLA": r.get("CLA"),
            "LBH": r.get("LBH"), "LBD": r.get("LBD"), "LBA": r.get("LBA"),
            "BVH": r.get("BVH"), "BVD": r.get("BVD"), "BVA": r.get("BVA"),
            "BFEH": r.get("BFEH"), "BFED": r.get("BFED"), "BFEA": r.get("BFEA"),
            # closing cols blank for upcoming
            "CLCH": pd.NA, "CLCD": pd.NA, "CLCA": pd.NA,
            "LBCH": pd.NA, "LBCD": pd.NA, "LBCA": pd.NA,
            "BVCH": pd.NA, "BVCD": pd.NA, "BVCA": pd.NA,
            "BFECH": pd.NA, "BFECD": pd.NA, "BFECA": pd.NA,
            "B365H": pd.NA, "B365D": pd.NA, "B365A": pd.NA,
            "B365CH": pd.NA, "B365CD": pd.NA, "B365CA": pd.NA,
        }
        rows.append(row)

    return pd.DataFrame(rows), pd.DataFrame(mapping_logs), pd.DataFrame(unmatched_logs)


def remove_old_upcoming(master: pd.DataFrame, new_rows: pd.DataFrame):
    if master.empty or new_rows.empty:
        return master
    # remove only existing unplayed rows for same fixture keys
    master = master.copy()
    master["_fixture_key"] = (
        master["Div"].astype(str).fillna("") + "|" +
        master["Date"].astype(str).fillna("") + "|" +
        master["HomeTeam"].astype(str).fillna("") + "|" +
        master["AwayTeam"].astype(str).fillna("")
    )
    new_keys = set(
        new_rows["Div"].astype(str).fillna("") + "|" +
        new_rows["Date"].astype(str).fillna("") + "|" +
        new_rows["HomeTeam"].astype(str).fillna("") + "|" +
        new_rows["AwayTeam"].astype(str).fillna("")
    )
    unplayed_mask = master["FTHG"].isna() & master["FTAG"].isna()
    master = master[~(unplayed_mask & master["_fixture_key"].isin(new_keys))].drop(columns=["_fixture_key"])
    return master


def main():
    print("===================================")
    print("APPEND API FIXTURES TO MASTER V3")
    print("Log dosyalari sifirdan yazilacak")
    print("===================================")

    if not Path(MASTER_FILE).exists():
        print(f"HATA: {MASTER_FILE} bulunamadi")
        return
    if not Path(ODDS_FILE).exists():
        print(f"HATA: {ODDS_FILE} bulunamadi")
        return

    master = pd.read_excel(MASTER_FILE)
    odds = pd.read_excel(ODDS_FILE)

    master = ensure_master_columns(master)

    latest, snapshot = pick_latest_snapshot(odds)
    print(f"Son snapshot: {latest}")
    print(f"Snapshot satir sayisi: {len(snapshot)}")

    manual_map = load_team_map()
    master_teams, norm_to_master = build_master_team_index(master)

    new_rows, map_log, unmatched = build_upcoming_rows(snapshot, manual_map, master_teams, norm_to_master)

    print(f"Master'a eklenecek satir sayisi: {len(new_rows)}")
    print(f"Map log satir sayisi: {len(map_log)}")
    print(f"Unmatched takim sayisi: {len(unmatched)}")

    master_clean = remove_old_upcoming(master, new_rows)
    out_master = pd.concat([master_clean, new_rows], ignore_index=True)

    # overwrite logs from this run only
    map_log.to_excel(MAP_LOG_FILE, index=False)
    unmatched.to_excel(UNMATCHED_FILE, index=False)
    out_master.to_excel(OUT_MASTER_FILE, index=False)

    print("===================================")
    print(f"Kaydedildi: {OUT_MASTER_FILE}")
    print(f"Kaydedildi: {MAP_LOG_FILE}")
    print(f"Kaydedildi: {UNMATCHED_FILE}")
    print("===================================")


if __name__ == "__main__":
    main()
