import pandas as pd
from pathlib import Path

SUGGEST_FILE = "team_name_map_suggestions.xlsx"
TEAM_MAP_FILE = "team_name_map.xlsx"
OUTPUT_FILE = "team_name_map.xlsx"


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


def load_approved_suggestions():
    if not Path(SUGGEST_FILE).exists():
        raise FileNotFoundError(f"{SUGGEST_FILE} bulunamadi")

    df = pd.read_excel(SUGGEST_FILE, sheet_name="Suggestions")
    needed = {"SourceTeam", "ApprovedMappedTeam", "SuggestedMappedTeam", "UseSuggestion"}
    missing = needed - set(df.columns)
    if missing:
        raise ValueError(f"Eksik kolonlar: {sorted(missing)}")

    df["SourceTeam"] = df["SourceTeam"].astype(str).str.strip()

    approved = []

    for _, row in df.iterrows():
        source = str(row.get("SourceTeam", "")).strip()
        approved_mapped = str(row.get("ApprovedMappedTeam", "")).strip()
        suggested = str(row.get("SuggestedMappedTeam", "")).strip()
        use_suggestion = row.get("UseSuggestion", 0)

        mapped = ""
        if approved_mapped:
            mapped = approved_mapped
        else:
            try:
                if int(use_suggestion) == 1 and suggested:
                    mapped = suggested
            except Exception:
                pass

        if source and mapped and source.lower() != "nan" and mapped.lower() != "nan":
            approved.append({"SourceTeam": source, "MappedTeam": mapped})

    return pd.DataFrame(approved)


def main():
    print("===================================")
    print("APPLY TEAM MAP SUGGESTIONS")
    print("===================================")

    existing = load_existing_map()
    approved = load_approved_suggestions()

    print("Mevcut map satiri:", len(existing))
    print("Onaylanan yeni satir:", len(approved))

    if approved.empty:
        print("Eklenecek onayli satir yok.")
        return

    merged = pd.concat([existing, approved], ignore_index=True)
    merged["SourceTeam"] = merged["SourceTeam"].astype(str).str.strip()
    merged["MappedTeam"] = merged["MappedTeam"].astype(str).str.strip()

    merged = merged.dropna(subset=["SourceTeam", "MappedTeam"])
    merged = merged[(merged["SourceTeam"] != "") & (merged["MappedTeam"] != "")]
    merged = merged.drop_duplicates(subset=["SourceTeam"], keep="last")
    merged = merged.sort_values(by=["SourceTeam"]).reset_index(drop=True)

    merged.to_excel(OUTPUT_FILE, index=False)

    print("Guncel map kaydedildi:", OUTPUT_FILE)
    print("Toplam map satiri:", len(merged))
    print("===================================")
    print("Sonraki adim:")
    print("append_api_fixtures_to_master_v3.py dosyasini tekrar calistir")
    print("===================================")


if __name__ == "__main__":
    main()
