import os
from datetime import datetime
from pathlib import Path
import pandas as pd
import requests

BASE_DIR = Path(__file__).resolve().parent
API_KEY = os.getenv('THE_ODDS_API_KEY', '').strip()
MASTER_FILE = BASE_DIR / 'merged_b365_closing.xlsx'
ARCHIVE_FILE = BASE_DIR / 'odds_archive.xlsx'
LEAGUE_MAP = {
    'E0': 'soccer_epl', 'E1': 'soccer_efl_champ', 'D1': 'soccer_germany_bundesliga', 'I1': 'soccer_italy_serie_a',
    'SP1': 'soccer_spain_la_liga', 'F1': 'soccer_france_ligue_one', 'N1': 'soccer_netherlands_eredivisie',
    'P1': 'soccer_portugal_primeira_liga', 'T1': 'soccer_turkey_super_league', 'G1': 'soccer_greece_super_league',
}
REGIONS_TO_TRY = ['uk', 'eu']
BOOKMAKER_COLUMN_MAP = {
    'coral': ('CLH', 'CLD', 'CLA'), 'ladbrokes_uk': ('LBH', 'LBD', 'LBA'), 'betvictor': ('BVH', 'BVD', 'BVA'), 'betfair_ex_uk': ('BFEH', 'BFED', 'BFEA'),
}


def fetch_region_data(sport_key, region):
    url = f'https://api.the-odds-api.com/v4/sports/{sport_key}/odds'
    params = {'apiKey': API_KEY, 'regions': region, 'markets': 'h2h', 'oddsFormat': 'decimal'}
    r = requests.get(url, params=params, timeout=30)
    if r.status_code != 200:
        print(f'  Region={region} status={r.status_code}')
        return []
    data = r.json()
    return data if isinstance(data, list) else []


def parse_h2h_outcomes(game, bookmaker_key):
    home = game.get('home_team'); away = game.get('away_team')
    for bookmaker in game.get('bookmakers', []):
        if bookmaker.get('key') != bookmaker_key:
            continue
        for market in bookmaker.get('markets', []):
            if market.get('key') != 'h2h':
                continue
            home_price = draw_price = away_price = None
            for o in market.get('outcomes', []):
                name = o.get('name'); price = o.get('price')
                if name == home:
                    home_price = price
                elif name == away:
                    away_price = price
                else:
                    draw_price = price
            return home_price, draw_price, away_price
    return None, None, None


def build_empty_row(archive_time):
    return {'ArchiveDateTime': archive_time, 'Div': None, 'SportKey': None, 'RegionUsed': None, 'EventId': None, 'MatchDate': None, 'HomeTeam': None, 'AwayTeam': None,
            'CLH': None, 'CLD': None, 'CLA': None, 'LBH': None, 'LBD': None, 'LBA': None, 'BVH': None, 'BVD': None, 'BVA': None, 'BFEH': None, 'BFED': None, 'BFEA': None, 'OddsFound': 0}


def main():
    print('===================================')
    print('Fixture + eşleşen bookmaker oranları çekiliyor')
    print('===================================')
    if not API_KEY:
        print('THE_ODDS_API_KEY tanımlı değil. Mevcut odds_archive korunuyor.')
        return 0
    if not MASTER_FILE.exists():
        print(f'HATA: {MASTER_FILE} bulunamadı.')
        return 1
    master = pd.read_excel(MASTER_FILE)
    leagues = sorted(master['Div'].dropna().astype(str).unique().tolist()) if 'Div' in master.columns else []
    supported = [l for l in leagues if l in LEAGUE_MAP]
    if not supported:
        print('Çekilecek lig bulunamadı.')
        return 0
    archive_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    rows = []
    for div in supported:
        sport_key = LEAGUE_MAP[div]
        seen_ids = set(); combined_games = []
        for region in REGIONS_TO_TRY:
            try:
                data = fetch_region_data(sport_key, region)
            except Exception as e:
                print(f'  Region={region} hata: {e}')
                data = []
            for game in data:
                event_id = game.get('id')
                if event_id in seen_ids:
                    continue
                seen_ids.add(event_id)
                combined_games.append((region, game))
        for region, game in combined_games:
            row = build_empty_row(archive_time)
            row.update({'Div': div, 'SportKey': sport_key, 'RegionUsed': region, 'EventId': game.get('id'), 'MatchDate': game.get('commence_time'), 'HomeTeam': game.get('home_team'), 'AwayTeam': game.get('away_team')})
            matched_count = 0
            for bookmaker_key, cols in BOOKMAKER_COLUMN_MAP.items():
                h, d, a = parse_h2h_outcomes(game, bookmaker_key)
                if h is not None or d is not None or a is not None:
                    row[cols[0]], row[cols[1]], row[cols[2]] = h, d, a
                    matched_count += 1
            row['OddsFound'] = 1 if matched_count > 0 else 0
            rows.append(row)
    if not rows:
        print('Hiç maç gelmedi. Dosya yazılmadı.')
        return 0
    df_new = pd.DataFrame(rows)
    if ARCHIVE_FILE.exists():
        try:
            df_old = pd.read_excel(ARCHIVE_FILE)
            df_old = df_old[~df_old['Div'].isin(supported)] if 'Div' in df_old.columns else df_old
            df = pd.concat([df_old, df_new], ignore_index=True)
        except Exception:
            df = df_new
    else:
        df = df_new
    df.to_excel(ARCHIVE_FILE, index=False)
    print(f'✔ odds_archive.xlsx güncellendi | Toplam satır: {len(df)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
