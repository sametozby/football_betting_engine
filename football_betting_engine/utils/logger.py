import os
from datetime import datetime


LOG_DIR = "logs"


def ensure_log_dir():

    if not os.path.exists(LOG_DIR):
        os.makedirs(LOG_DIR)


def write_log(message, log_type="system"):

    ensure_log_dir()

    filename = f"{LOG_DIR}/{log_type}.log"

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    line = f"[{now}] {message}\n"

    with open(filename, "a", encoding="utf-8") as f:
        f.write(line)