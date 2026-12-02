"""Loads config.yaml and defines where every file lives."""

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_MAPPING = ROOT / "data" / "mapping"
DATA_PROCESSED = ROOT / "data" / "processed"
PAGEVIEWS_DIR = DATA_RAW / "pageviews"

MEMBERS_FILE = DATA_RAW / "sp500_members.csv"
MAPPING_FILE = DATA_MAPPING / "wikipedia_mapping.csv"


def load_config(path: Path = ROOT / "config.yaml") -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def ensure_dirs() -> None:
    for folder in (DATA_RAW, DATA_MAPPING, DATA_PROCESSED, PAGEVIEWS_DIR):
        folder.mkdir(parents=True, exist_ok=True)
