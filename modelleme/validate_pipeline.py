import pandas as pd
from pathlib import Path

ODDS_FILE = "odds_archive.xlsx"
MASTER_FILE = "merged_master_matched_bookmakers.xlsx"
MAP_LOG = "append_team_mapping_log.xlsx"
UNMATCHED = "append_unmatched_teams.xlsx"

print("===================================")
print("PIPELINE KONTROL")
print("===================================")

# -------------------
# Odds archive kontrol
# -------------------

if not Path(ODDS_FILE).exists():
    print("odds_archive.xlsx bulunamadı")
else:

    df = pd.read_excel(ODDS_FILE)

    last_time = df["ArchiveDateTime"].max()

    snapshot = df[df["ArchiveDateTime"] == last_time]

    print("\nODDS API")
    print("Son snapshot zamanı:", last_time)
    print("Toplam maç:", len(snapshot))

    if "OddsFound" in snapshot.columns:
        print("Oran bulunan:", (snapshot["OddsFound"] == 1).sum())
        print("Oran bulunmayan:", (snapshot["OddsFound"] == 0).sum())


# -------------------
# Master kontrol
# -------------------

if not Path(MASTER_FILE).exists():
    print("\nMaster dosya bulunamadı")
else:

    master = pd.read_excel(MASTER_FILE)

    upcoming = master[
        master["FTHG"].isna() &
        master["FTAG"].isna()
    ]

    print("\nMASTER DOSYA")
    print("Toplam satır:", len(master))
    print("Upcoming maç:", len(upcoming))

    odds_cols = [
        "CLH","LBH","BVH","BFEH"
    ]

    found = upcoming[odds_cols].notna().any(axis=1).sum()

    print("Oran bulunan upcoming:", found)


# -------------------
# Mapping log
# -------------------

if Path(MAP_LOG).exists():

    log = pd.read_excel(MAP_LOG)

    print("\nTEAM NAME MAP")
    print("Toplam eşleşme:", len(log))

else:

    print("\nTeam mapping log bulunamadı")


# -------------------
# Unmatched
# -------------------

if Path(UNMATCHED).exists():

    un = pd.read_excel(UNMATCHED)

    print("\nEŞLEŞMEYEN TAKIM")
    print("Toplam:", len(un))

else:

    print("\nEşleşmeyen takım yok")

print("\n===================================")
print("KONTROL TAMAMLANDI")
print("===================================")