import pandas as pd
import requests
from datetime import datetime
from pathlib import Path

API_KEY = "b660a8a1eaea4c9de8d354fd163f8e0d"

MASTER_FILE = "merged_b365_closing.xlsx"
ARCHIVE_FILE = "odds_archive.xlsx"

# Bizde olup kullanacağımız ligler
# B1 özellikle çıkarıldı
LEAGUE_MAP = {
    "E0": "soccer_epl",
    "E1": "soccer_efl_champ",
    "D1": "soccer_germany_bundesliga",
    "I1": "soccer_italy_serie_a",
    "SP1": "soccer_spain_la_liga",
    "F1": "soccer_france_ligue_one",
    "N1": "soccer_netherlands_eredivisie",
    "P1": "soccer_portugal_primeira_liga",
    "T1": "soccer_turkey_super_league",
    "G1": "soccer_greece_super_league",
}

REGIONS_TO_TRY = ["uk", "eu"]

# Excel kolonlarınla eşleşen bookmakerlar
BOOKMAKER_COLUMN_MAP = {
    "coral": ("CLH", "CLD", "CLA"),
    "ladbrokes_uk": ("LBH", "LBD", "LBA"),
    "betvictor": ("BVH", "BVD", "BVA"),
    "betfair_ex_uk": ("BFEH", "BFED", "BFEA"),
}


def fetch_region_data(sport_key: str, region: str):
    url = f"https://api.the-odds-api.com/v4/sports/{sport_key}/odds"
    params = {
        "apiKey": API_KEY,
        "regions": region,
        "markets": "h2h",   # sadece 1X2
        "oddsFormat": "decimal",
    }

    try:
        r = requests.get(url, params=params, timeout=30)
        print(f"  Region={region} status={r.status_code}")

        if r.status_code != 200:
            print("  Hata:", r.text[:500])
            return []

        data = r.json()
        return data if isinstance(data, list) else []

    except Exception as e:
        print(f"  Region={region} hata: {e}")
        return []


def parse_h2h_outcomes(game, bookmaker_key):
    home = game.get("home_team")
    away = game.get("away_team")

    for bookmaker in game.get("bookmakers", []):
        if bookmaker.get("key") != bookmaker_key:
            continue

        for market in bookmaker.get("markets", []):
            if market.get("key") != "h2h":
                continue

            home_price = None
            draw_price = None
            away_price = None

            for o in market.get("outcomes", []):
                name = o.get("name")
                price = o.get("price")

                if name == home:
                    home_price = price
                elif name == away:
                    away_price = price
                else:
                    draw_price = price

            return home_price, draw_price, away_price

    return None, None, None


def build_empty_row(archive_time):
    return {
        "ArchiveDateTime": archive_time,
        "Div": None,
        "SportKey": None,
        "RegionUsed": None,
        "EventId": None,
        "MatchDate": None,
        "HomeTeam": None,
        "AwayTeam": None,

        "CLH": None, "CLD": None, "CLA": None,
        "LBH": None, "LBD": None, "LBA": None,
        "BVH": None, "BVD": None, "BVA": None,
        "BFEH": None, "BFED": None, "BFEA": None,

        "OddsFound": 0,
    }


def main():
    print("===================================")
    print("Fixture + eşleşen bookmaker oranları çekiliyor")
    print("B1 çekilmeyecek")
    print("AH yok, sadece 1X2")
    print("Oran olmasa bile maç kaydedilecek")
    print("===================================")

    if not Path(MASTER_FILE).exists():
        print(f"HATA: {MASTER_FILE} bulunamadı.")
        return

    master = pd.read_excel(MASTER_FILE)

    if "Div" not in master.columns:
        print("HATA: master dosyada 'Div' kolonu yok.")
        return

    leagues = sorted(master["Div"].dropna().astype(str).unique().tolist())
    supported = [l for l in leagues if l in LEAGUE_MAP]

    print("Master içindeki ligler:", leagues)
    print("Çekilecek ligler:", supported)

    if not supported:
        print("Çekilecek lig bulunamadı.")
        return

    archive_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    rows = []

    for div in supported:
        sport_key = LEAGUE_MAP[div]
        print(f"\nLig çekiliyor: {div} -> {sport_key}")

        seen_ids = set()
        combined_games = []

        for region in REGIONS_TO_TRY:
            data = fetch_region_data(sport_key, region)
            print(f"  Region={region} maç sayısı: {len(data)}")

            for game in data:
                event_id = game.get("id")
                if event_id in seen_ids:
                    continue
                seen_ids.add(event_id)
                combined_games.append((region, game))

        print("  Tekilleştirilmiş maç sayısı:", len(combined_games))

        for region, game in combined_games:
            row = build_empty_row(archive_time)
            row["Div"] = div
            row["SportKey"] = sport_key
            row["RegionUsed"] = region
            row["EventId"] = game.get("id")
            row["MatchDate"] = game.get("commence_time")
            row["HomeTeam"] = game.get("home_team")
            row["AwayTeam"] = game.get("away_team")

            matched_count = 0

            for bookmaker_key, cols in BOOKMAKER_COLUMN_MAP.items():
                h, d, a = parse_h2h_outcomes(game, bookmaker_key)

                if h is not None or d is not None or a is not None:
                    row[cols[0]] = h
                    row[cols[1]] = d
                    row[cols[2]] = a
                    matched_count += 1

            if matched_count > 0:
                row["OddsFound"] = 1
                print(
                    f"  Oran bulundu -> {row['HomeTeam']} vs {row['AwayTeam']} | "
                    f"eşleşen bookmaker sayısı: {matched_count}"
                )
            else:
                row["OddsFound"] = 0
                print(
                    f"  Oran yok ama maç kaydedildi -> "
                    f"{row['HomeTeam']} vs {row['AwayTeam']}"
                )

            rows.append(row)

    df_new = pd.DataFrame(rows)

    print("\nYeni veri satırı:", len(df_new))

    if df_new.empty:
        print("Hiç maç gelmedi. Dosya yazılmadı.")
        return

    if Path(ARCHIVE_FILE).exists():
        try:
            df_old = pd.read_excel(ARCHIVE_FILE)

            # Bu çalışmada çekilen liglerin eski kayıtlarını temizle
            df_old = df_old[~df_old["Div"].isin(supported)]

            # Brezilya eski kaydı varsa da sil
            if "Div" in df_old.columns:
                df_old = df_old[df_old["Div"] != "B1"]

            df = pd.concat([df_old, df_new], ignore_index=True)

        except Exception as e:
            print("Eski archive okunamadı, yeni dosya yazılacak:", e)
            df = df_new
    else:
        df = df_new

    # Son güvenlik
    if "Div" in df.columns:
        df = df[df["Div"] != "B1"]

    # Kolon sırası
    ordered_cols = [
        "ArchiveDateTime", "Div", "SportKey", "RegionUsed", "EventId",
        "MatchDate", "HomeTeam", "AwayTeam",
        "CLH", "CLD", "CLA",
        "LBH", "LBD", "LBA",
        "BVH", "BVD", "BVA",
        "BFEH", "BFED", "BFEA",
        "OddsFound"
    ]
    df = df[[c for c in ordered_cols if c in df.columns]]

    df.to_excel(ARCHIVE_FILE, index=False)

    print("===================================")
    print("✔ odds_archive.xlsx güncellendi")
    print("Toplam satır:", len(df))
    print("===================================")


if __name__ == "__main__":
    main()