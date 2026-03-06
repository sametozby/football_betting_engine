from pathlib import Path
import pandas as pd
from utils.config import load_config
from utils.path_utils import BASE_DIR, MODELLEME_DIR, RAW_DIR, PROCESSED_DIR


NUMERIC_CANDIDATES = [
    'FTHG', 'FTAG', 'HTHG', 'HTAG', 'HS', 'AS', 'HST', 'AST', 'HF', 'AF', 'HC', 'AC', 'HY', 'AY', 'HR', 'AR',
    'B365H', 'B365D', 'B365A', 'B365CH', 'B365CD', 'B365CA',
    'CLH', 'CLD', 'CLA', 'CLCH', 'CLCD', 'CLCA',
    'LBH', 'LBD', 'LBA', 'LBCH', 'LBCD', 'LBCA',
    'BVH', 'BVD', 'BVA', 'BVCH', 'BVCD', 'BVCA',
    'BFEH', 'BFED', 'BFEA', 'BFECH', 'BFECD', 'BFECA',
]


def _clean_df(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    if 'ï»¿Div' in df.columns and 'Div' not in df.columns:
        df = df.rename(columns={'ï»¿Div': 'Div'})
    if 'Date' in df.columns:
        parsed = pd.to_datetime(df['Date'], errors='coerce')
        alt = pd.to_datetime(df['Date'], errors='coerce', dayfirst=True)
        df['Date'] = parsed.fillna(alt)
    for col in ['HomeTeam', 'AwayTeam', 'Div', 'Season']:
        if col in df.columns:
            df[col] = df[col].astype('string').str.strip()
    for c in NUMERIC_CANDIDATES:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors='coerce')
    if {'HomeTeam', 'AwayTeam'}.issubset(df.columns):
        df = df.dropna(subset=['HomeTeam', 'AwayTeam'])
    df = df.drop(columns=[c for c in df.columns if str(c).startswith('Unnamed')], errors='ignore')
    return df.reset_index(drop=True)


def resolve_default_dataset() -> Path:
    cfg = load_config()
    rel = cfg.get('data', {}).get('default_dataset', 'modelleme/merged_master_matched_bookmakers.xlsx')
    candidates = [
        BASE_DIR / rel,
        MODELLEME_DIR / 'merged_master_matched_bookmakers.xlsx',
        RAW_DIR / 'merged_master_matched_bookmakers.xlsx',
        PROCESSED_DIR / 'master_processed.xlsx',
    ]
    for p in candidates:
        if p.exists():
            return p
    raise FileNotFoundError('Varsayılan dataset bulunamadı.')


def load_data(file=None) -> pd.DataFrame:
    if file is None:
        path = resolve_default_dataset()
        df = pd.read_excel(path)
    else:
        df = pd.read_excel(file)
    return _clean_df(df)
