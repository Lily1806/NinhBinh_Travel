"""Nạp từ vựng chuẩn từ `config/vocab.yaml` làm nguồn kiểm tra duy nhất cho Pydantic và ETL."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
VOCAB_PATH = ROOT / "config" / "vocab.yaml"


@lru_cache(maxsize=1)
def load_vocab() -> dict[str, Any]:
    return yaml.safe_load(VOCAB_PATH.read_text(encoding="utf-8"))


def allowed_set(key: str) -> set[str]:
    v = load_vocab()[key]
    if isinstance(v, dict):
        return {str(k) for k in v}
    return {str(x) for x in v}
