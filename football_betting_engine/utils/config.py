import os
from pathlib import Path
import yaml
from utils.path_utils import BASE_DIR

DEFAULT_CONFIG = {
    'odds_api': {
        'api_key': '',
        'regions': 'uk,eu',
        'markets': 'h2h',
    },
    'data': {
        'default_dataset': 'modelleme/merged_master_matched_bookmakers.xlsx',
    }
}


def load_config():
    config_path = BASE_DIR / 'config.yaml'
    if config_path.exists():
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                cfg = yaml.safe_load(f) or {}
        except Exception:
            cfg = {}
    else:
        cfg = {}

    merged = DEFAULT_CONFIG.copy()
    for key, value in cfg.items() if isinstance(cfg, dict) else []:
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = {**merged[key], **value}
        else:
            merged[key] = value

    env_key = os.getenv('THE_ODDS_API_KEY', '').strip()
    if env_key:
        merged.setdefault('odds_api', {})['api_key'] = env_key
    return merged
