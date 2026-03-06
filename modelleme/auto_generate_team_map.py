import pandas as pd
from pathlib import Path
from difflib import get_close_matches
import re
import unicodedata

MASTER_FILE = "merged_master_matched_bookmakers.xlsx"
UNMATCHED_FILE = "append_unmatched_teams.xlsx"
TEAM_MAP_FILE = "team_name_map.xlsx"
SUGGEST_FILE = "team_name_map_suggestions.xlsx"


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


def load_existing_map():
    if not Path(TEAM_MAP_FILE).exists():
        return pd.DataFrame(columns=["SourceTeam", "MappedTeam"])
    try:
        df = pd.read_excel(TEAM_MAP_FILE)
        if "SourceTeam" not in df.columns or "MappedTeam" not in df.columns:
            return pd.DataFrame(columns=["SourceTeam", "MappedTeam"])
        return df[["SourceTeam", "MappedTeam"]].dropna(how="all")
    except Exception:
        return pd.DataFrame(columns=["SourceTeam", "MappedTeam"])


def build_master_team_list(master: pd.DataFrame):
    teams = pd.unique(pd.concat([
        master["HomeTeam"].dropna().astype(str),
        master["AwayTeam"].dropna().astype(str)
    ], ignore_index=True))
    teams = sorted(set(str(t).strip() for t in teams if str(t).strip()))
    return teams


def suggest_team(source_team: str, master_teams: list[str]):
    src_norm = normalize_name(source_team)

    # exact normalized match first
    norm_map = {}
    for t in master_teams:
        n = normalize_name(t)
        if n and n not in norm_map:
            norm_map[n] = t

    if src_norm in norm_map:
        return norm_map[src_norm], "normalized_exact", 1.00

    # fuzzy on normalized names
    norm_candidates = list(norm_map.keys())
    match = get_close_matches(src_norm, norm_candidates, n=1, cutoff=0.70)
    if match:
        best_norm = match[0]
        best = norm_map[best_norm]
        # rough similarity proxy from SequenceMatcher through get_close_matches cutoff not exposed
        # keep a practical score label
        return best, "fuzzy_normalized", 0.70

    # fuzzy on raw names as fallback
    raw_match = get_close_matches(str(source_team), master_teams, n=1, cutoff=0.60)
    if raw_match:
        return raw_match[0], "fuzzy_raw", 0.60

    return "", "no_suggestion", 0.00


def main():
    print("===================================")
    print("AUTO GENERATE TEAM MAP")
    print("===================================")

    if not Path(MASTER_FILE).exists():
        print(f"HATA: {MASTER_FILE} bulunamadi")
        return

    if not Path(UNMATCHED_FILE).exists():
        print(f"HATA: {UNMATCHED_FILE} bulunamadi")
        return

    master = pd.read_excel(MASTER_FILE)
    unmatched = pd.read_excel(UNMATCHED_FILE)

    if "SourceTeam" not in unmatched.columns:
        print("HATA: append_unmatched_teams.xlsx icinde SourceTeam kolonu yok")
        return

    master_teams = build_master_team_list(master)
    print("Master takim sayisi:", len(master_teams))

    existing_map = load_existing_map()
    existing_sources = set(existing_map["SourceTeam"].dropna().astype(str).str.strip())

    unmatched_teams = (
        unmatched["SourceTeam"]
        .dropna()
        .astype(str)
        .str.strip()
        .drop_duplicates()
        .tolist()
    )

    print("Unmatched benzersiz takim sayisi:", len(unmatched_teams))

    rows = []
    for src in unmatched_teams:
        if src in existing_sources:
            continue

        suggested, method, score = suggest_team(src, master_teams)

        rows.append({
            "SourceTeam": src,
            "SuggestedMappedTeam": suggested,
            "SuggestionMethod": method,
            "SuggestionScore": score,
            "ApprovedMappedTeam": "",
            "UseSuggestion": 1 if suggested else 0,
            "Notes": "",
        })

    suggest_df = pd.DataFrame(rows).sort_values(
        by=["UseSuggestion", "SourceTeam"],
        ascending=[False, True]
    ) if rows else pd.DataFrame(columns=[
        "SourceTeam", "SuggestedMappedTeam", "SuggestionMethod",
        "SuggestionScore", "ApprovedMappedTeam", "UseSuggestion", "Notes"
    ])

    with pd.ExcelWriter(SUGGEST_FILE, engine="openpyxl") as writer:
        suggest_df.to_excel(writer, sheet_name="Suggestions", index=False)
        existing_map.to_excel(writer, sheet_name="ExistingMap", index=False)

    print("Oneri dosyasi kaydedildi:", SUGGEST_FILE)
    print("Yeni oneriler:", len(suggest_df))
    print("===================================")
    print("Kullanım:")
    print("1) Suggestions sheet'ini ac")
    print("2) Dogruysa ApprovedMappedTeam kolonunu doldur")
    print("3) Sonra bu satirlari team_name_map.xlsx icine ekle")
    print("===================================")


if __name__ == "__main__":
    main()
