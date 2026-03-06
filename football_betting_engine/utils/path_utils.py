from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / 'data'
RAW_DIR = DATA_DIR / 'raw'
PROCESSED_DIR = DATA_DIR / 'processed'
DATABASE_DIR = BASE_DIR / 'database'
MODELLEME_DIR = BASE_DIR / 'modelleme'
LOGS_DIR = BASE_DIR / 'logs'

for p in [DATA_DIR, RAW_DIR, PROCESSED_DIR, DATABASE_DIR, MODELLEME_DIR, LOGS_DIR]:
    p.mkdir(parents=True, exist_ok=True)
