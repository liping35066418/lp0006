import os
import yaml
from pathlib import Path
from typing import Any, Dict


BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config" / "config.yaml"


def load_config() -> Dict[str, Any]:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    cfg["base_dir"] = str(BASE_DIR)
    return cfg


def ensure_dirs(cfg: Dict[str, Any]) -> None:
    log_dir = BASE_DIR / cfg["logging"]["dir"]
    data_dir = BASE_DIR / "data"
    export_dir = BASE_DIR / "exports"
    log_dir.mkdir(parents=True, exist_ok=True)
    data_dir.mkdir(parents=True, exist_ok=True)
    export_dir.mkdir(parents=True, exist_ok=True)


config = load_config()
ensure_dirs(config)
