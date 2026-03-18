"""Load config from config.yaml and optional config.local.yaml and .env."""
import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent


def load_config():
    config_path = BASE_DIR / "config.yaml"
    local_path = BASE_DIR / "config.local.yaml"
    cfg = {}
    if config_path.exists():
        with open(config_path, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f) or {}
    if local_path.exists():
        with open(local_path, "r", encoding="utf-8") as f:
            local = yaml.safe_load(f) or {}
            deep_merge(cfg, local)
    # Env overrides for DB
    if os.getenv("DB_CONNECTION_STRING"):
        cfg.setdefault("database", {})["connection_string"] = os.getenv("DB_CONNECTION_STRING")
    if os.getenv("DB_HOST"):
        cfg.setdefault("database", {})["host"] = os.getenv("DB_HOST")
    if os.getenv("DB_PORT"):
        cfg.setdefault("database", {})["port"] = os.getenv("DB_PORT")
    if os.getenv("DB_SERVICE"):
        cfg.setdefault("database", {})["service_name"] = os.getenv("DB_SERVICE")
    if os.getenv("DB_USER"):
        cfg.setdefault("database", {})["user"] = os.getenv("DB_USER")
    if os.getenv("DB_PASSWORD"):
        cfg.setdefault("database", {})["password"] = os.getenv("DB_PASSWORD")
    if os.getenv("VTS_BASE_URL"):
        cfg.setdefault("vts", {})["base_url"] = os.getenv("VTS_BASE_URL")
    return cfg


def deep_merge(base: dict, override: dict) -> None:
    for k, v in override.items():
        if k in base and isinstance(base[k], dict) and isinstance(v, dict):
            deep_merge(base[k], v)
        else:
            base[k] = v


config = load_config()
