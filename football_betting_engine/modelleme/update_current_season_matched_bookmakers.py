import io
from pathlib import Path
import pandas as pd
import requests

BASE_DIR = Path(__file__).resolve().parent
MASTER_FILE = BASE_DIR / 'merged_master_matched_bookmakers.xlsx'
DOWNLOAD_URL = 'https://www.football-data.co.uk/mmz4281/2526/all-euro-data-2025-2026.xlsx'
SEASON_TO_REPLACE = '2025-2026'
KEEP_COLS = [
    'Div', 'Season', 'Date', 'Time', 'HomeTeam', 'AwayTeam', 'FTHG', 'FTAG', 'FTR', 'HTHG', 'HTAG', 'HTR',
    'HS', 'AS', 'HST', 'AST', 'HF', 'AF', 'HC', 'AC', 'HY', 'AY', 'HR', 'AR', 'B365H', 'B365D', 'B365A',
    'B365CH', 'B365CD', 'B365CA', 'CLH', 'CLD', 'CLA', 'CLCH', 'CLCD', 'CLCA', 'LBH', 'LBD', 'LBA', 'LBCH',
    'LBCD', 'LBCA', 'BVH', 'BVD', 'BVA', 'BVCH', 'BVCD', 'BVCA', 'BFEH', 'BFED', 'BFEA', 'BFECH', 'BFECD', 'BFECA'
]


def clean_df(df):
    if 'ï»¿Div' in df.columns and 'Div' not in df.columns:
        df = df.rename(columns={'ï»¿Div': 'Div'})
    df = df.drop(columns=[c for c in df.columns if str(c).startswith('Unnamed')], errors='ignore')
    df['Season'] = SEASON_TO_REPLACE
    cols = [c for c in KEEP_COLS if c in df.columns]
    df = df[cols].copy()
    for c in KEEP_COLS:
        if c not in df.columns:
            df[c] = pd.NA
    for c in ['Div', 'HomeTeam', 'AwayTeam']:
        if c in df.columns:
            df[c] = df[c].astype('string').str.strip()
    parsed = pd.to_datetime(df['Date'], errors='coerce', dayfirst=True)
    df['Date'] = parsed.dt.strftime('%Y-%m-%d').fillna(df['Date'].astype('string'))
    return df[KEEP_COLS]


def main():
    print('Football-data 2025-2026 indiriliyor...')
    try:
        resp = requests.get(DOWNLOAD_URL, timeout=60)
        resp.raise_for_status()
    except Exception as e:
        print(f'İndirme başarısız, mevcut dosya korunuyor: {e}')
        return 0
    xls = pd.ExcelFile(io.BytesIO(resp.content))
    dfs = [clean_df(pd.read_excel(xls, sheet_name=s)) for s in xls.sheet_names]
    dfs = [d for d in dfs if not d.empty]
    if not dfs:
        print('Güncel sezon verisi okunamadı.')
        return 0
    new_data = pd.concat(dfs, ignore_index=True)
    master = pd.read_excel(MASTER_FILE) if MASTER_FILE.exists() else pd.DataFrame(columns=KEEP_COLS)
    for c in KEEP_COLS:
        if c not in master.columns:
            master[c] = pd.NA
    if 'Season' in master.columns:
        master = master[master['Season'].astype('string') != SEASON_TO_REPLACE]
    master = pd.concat([master[KEEP_COLS], new_data[KEEP_COLS]], ignore_index=True)
    master = master.drop_duplicates(subset=['Season', 'Div', 'Date', 'HomeTeam', 'AwayTeam'], keep='last')
    master.to_excel(MASTER_FILE, index=False)
    print('✔ 2025-2026 güncellendi')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
