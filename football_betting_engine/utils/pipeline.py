from pathlib import Path
import shutil
import pandas as pd
from utils.data_loader import load_data
from utils.database import sync_matches, init_db
from utils.path_utils import MODELLEME_DIR, RAW_DIR, PROCESSED_DIR

MASTER_NAME = 'merged_master_matched_bookmakers.xlsx'


def refresh_local_artifacts():
    init_db()
    src = MODELLEME_DIR / MASTER_NAME
    if src.exists():
        shutil.copy2(src, RAW_DIR / MASTER_NAME)
    df = load_data()
    processed_path = PROCESSED_DIR / 'master_processed.xlsx'
    df.to_excel(processed_path, index=False)
    sync_matches(df)
    return df, processed_path
