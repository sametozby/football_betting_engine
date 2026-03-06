from __future__ import annotations

import re
import unicodedata
from collections import Counter
from difflib import get_close_matches
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
MASTER_FILE = BASE_DIR / "merged_b365_closing.xlsx"
ODDS_FILE = BASE_DIR / "odds_archive.xlsx"
MAP_FILE = BASE_DIR / "team_name_map.xlsx"
UNMATCHED_FILE = BASE_DIR / "unmatched_teams.xlsx"
MATCHED_FILE = BASE_DIR / "odds_archive_matched.xlsx"


def log(msg: str) -> None:
    print(msg, flush=True)


def normalize_name(name: str) -> str:
    if pd.isna(name):
        return ""
    text = str(name).strip().lower()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))

    replacements = {
        "&": " and ",
        "utd": "united",
        "st. ": "saint ",
        "st ": "saint ",
        "fc": "",
        "cf": "",
        "ac ": "",
        "sc ": "",
        "nk ": "",
        "fk ": "",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)

    text = re.sub(r"[^a-z0-9]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def load_master_teams() -> tuple[pd.DataFrame, set[str], dict[str, list[str]]]:
    if not MASTER_FILE.exists():
        raise FileNotFoundError(f"Master dosya bulunamadı: {MASTER_FILE}")

    master = pd.read_excel(MASTER_FILE)
    teams = pd.Series(pd.concat([master["HomeTeam"], master["AwayTeam"]], ignore_index=True).dropna().astype(str).str.strip().unique())
    normalized_to_master = {}
    for team in teams:
        norm = normalize_name(team)
        normalized_to_master.setdefault(norm, []).append(team)

    return master, set(teams.tolist()), normalized_to_master


def load_odds() -> pd.DataFrame:
    if not ODDS_FILE.exists():
        raise FileNotFoundError(f"Odds arşiv dosyası bulunamadı: {ODDS_FILE}")
    odds = pd.read_excel(ODDS_FILE)
    return odds


def load_manual_map() -> dict[str, str]:
    if not MAP_FILE.exists():
        log("team_name_map.xlsx bulunamadı. Boş map ile devam ediliyor.")
        return {}

    try:
        df = pd.read_excel(MAP_FILE, sheet_name="MAP")
    except Exception:
        df = pd.read_excel(MAP_FILE)

    if "SourceTeam" not in df.columns or "MappedTeam" not in df.columns:
        log("team_name_map.xlsx içinde SourceTeam / MappedTeam kolonları yok. Boş map ile devam ediliyor.")
        return {}

    df = df.dropna(subset=["SourceTeam", "MappedTeam"], how="any").copy()
    df["SourceTeam"] = df["SourceTeam"].astype(str).str.strip()
    df["MappedTeam"] = df["MappedTeam"].astype(str).str.strip()
    df = df[(df["SourceTeam"] != "") & (df["MappedTeam"] != "")]

    manual = {normalize_name(src): dst for src, dst in zip(df["SourceTeam"], df["MappedTeam"])}
    log(f"Manuel map satırı: {len(manual)}")
    return manual


def match_team(name: str, manual_map: dict[str, str], normalized_to_master: dict[str, list[str]]) -> tuple[str | None, str, str | None]:
    norm = normalize_name(name)

    if norm in manual_map:
        return manual_map[norm], "manual", None

    candidates = normalized_to_master.get(norm, [])
    if len(candidates) == 1:
        return candidates[0], "exact_normalized", None
    if len(candidates) > 1:
        return candidates[0], "ambiguous_exact_first", None

    all_norms = list(normalized_to_master.keys())
    suggestion = None
    close = get_close_matches(norm, all_norms, n=1, cutoff=0.86)
    if close:
        maybe = normalized_to_master.get(close[0], [])
        if maybe:
            suggestion = maybe[0]

    return None, "unmatched", suggestion


def create_unmatched_report(odds: pd.DataFrame, manual_map: dict[str, str], normalized_to_master: dict[str, list[str]]) -> pd.DataFrame:
    odds_teams = pd.concat([odds["HomeTeam"], odds["AwayTeam"]], ignore_index=True).dropna().astype(str).str.strip()
    counts = Counter(odds_teams.tolist())

    rows = []
    seen = set()
    for team, count in counts.items():
        if team in seen:
            continue
        seen.add(team)
        mapped, method, suggestion = match_team(team, manual_map, normalized_to_master)
        if mapped is None:
            rows.append({
                "SourceTeam": team,
                "NormalizedSource": normalize_name(team),
                "OccurrencesInOddsArchive": count,
                "SuggestedMappedTeam": suggestion,
                "Action": "Fill MappedTeam in team_name_map.xlsx",
            })

    report = pd.DataFrame(rows)
    if not report.empty:
        report = report.sort_values(["OccurrencesInOddsArchive", "SourceTeam"], ascending=[False, True]).reset_index(drop=True)
    return report


def apply_matching(odds: pd.DataFrame, manual_map: dict[str, str], normalized_to_master: dict[str, list[str]]) -> pd.DataFrame:
    odds = odds.copy()

    home_map = []
    home_method = []
    away_map = []
    away_method = []

    for team in odds["HomeTeam"].fillna(""):
        mapped, method, _ = match_team(team, manual_map, normalized_to_master)
        home_map.append(mapped)
        home_method.append(method)

    for team in odds["AwayTeam"].fillna(""):
        mapped, method, _ = match_team(team, manual_map, normalized_to_master)
        away_map.append(mapped)
        away_method.append(method)

    odds["HomeTeamMapped"] = home_map
    odds["AwayTeamMapped"] = away_map
    odds["HomeMatchMethod"] = home_method
    odds["AwayMatchMethod"] = away_method
    odds["MatchReady"] = odds["HomeTeamMapped"].notna() & odds["AwayTeamMapped"].notna()

    return odds


def save_outputs(matched: pd.DataFrame, unmatched: pd.DataFrame) -> None:
    matched.to_excel(MATCHED_FILE, index=False)
    with pd.ExcelWriter(UNMATCHED_FILE, engine="openpyxl") as writer:
        unmatched.to_excel(writer, sheet_name="UNMATCHED", index=False)
        if unmatched.empty:
            pd.DataFrame([{"Info": "No unmatched teams. Everything matched."}]).to_excel(writer, sheet_name="INFO", index=False)


def main() -> int:
    log("===================================")
    log("Team name matcher basladi")
    log("===================================")

    _, _, normalized_to_master = load_master_teams()
    odds = load_odds()
    manual_map = load_manual_map()

    log(f"Odds archive satiri: {len(odds)}")
    log(f"Master takim havuzu: {len(normalized_to_master)}")

    unmatched = create_unmatched_report(odds, manual_map, normalized_to_master)
    matched = apply_matching(odds, manual_map, normalized_to_master)

    save_outputs(matched, unmatched)

    ready_count = int(matched["MatchReady"].sum())
    not_ready_count = int((~matched["MatchReady"]).sum())

    log(f"Eslesmis satir: {ready_count}")
    log(f"Eslesmemis satir: {not_ready_count}")
    log(f"Kaydedildi: {MATCHED_FILE.name}")
    log(f"Kaydedildi: {UNMATCHED_FILE.name}")
    log("===================================")
    log("Bitti")
    log("===================================")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
