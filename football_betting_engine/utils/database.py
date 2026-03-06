import sqlite3
from pathlib import Path
import pandas as pd
from utils.path_utils import DATABASE_DIR

DB_PATH = DATABASE_DIR / 'football_betting_engine.db'


def get_conn():
    DATABASE_DIR.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(DB_PATH)


def init_db():
    with get_conn() as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS matches (Date TEXT, Div TEXT, Season TEXT, HomeTeam TEXT, AwayTeam TEXT, FTHG REAL, FTAG REAL, B365CH REAL, B365CD REAL, B365CA REAL)')
        conn.execute('CREATE TABLE IF NOT EXISTS odds (Date TEXT, Div TEXT, HomeTeam TEXT, AwayTeam TEXT, B365CH REAL, B365CD REAL, B365CA REAL, CLH REAL, CLD REAL, CLA REAL, ArchiveDateTime TEXT)')
        conn.execute('CREATE TABLE IF NOT EXISTS predictions (created_at TEXT, Match TEXT, Market TEXT, Probability REAL, Odds REAL, Confidence REAL, RiskLevel TEXT)')
        conn.execute('CREATE TABLE IF NOT EXISTS results (Match TEXT, Result TEXT, FTHG REAL, FTAG REAL, Date TEXT)')
        conn.execute('CREATE TABLE IF NOT EXISTS model_performance (created_at TEXT, metric TEXT, value REAL, note TEXT)')
        conn.commit()


def sync_matches(df: pd.DataFrame):
    init_db()
    cols = [c for c in ['Date', 'Div', 'Season', 'HomeTeam', 'AwayTeam', 'FTHG', 'FTAG', 'B365CH', 'B365CD', 'B365CA'] if c in df.columns]
    with get_conn() as conn:
        conn.execute('DELETE FROM matches')
        df[cols].to_sql('matches', conn, if_exists='append', index=False)
        odd_cols = [c for c in ['Date', 'Div', 'HomeTeam', 'AwayTeam', 'B365CH', 'B365CD', 'B365CA', 'CLH', 'CLD', 'CLA', 'ArchiveDateTime'] if c in df.columns]
        conn.execute('DELETE FROM odds')
        df[odd_cols].to_sql('odds', conn, if_exists='append', index=False)
        conn.commit()
