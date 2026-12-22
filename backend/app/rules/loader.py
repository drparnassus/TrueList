"""Load and validate a rule pack from disk."""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import ValidationError

from app.contracts.rule_pack import RulePack

RULES_DIR = Path(__file__).resolve().parent
DEFAULT_PACK_PATH = RULES_DIR / "default_pack.json"


def load_rule_pack(path: str | Path) -> RulePack:
    """Read a JSON rule pack and validate it against the frozen schema."""
    pack_path = Path(path)
    try:
        payload = json.loads(pack_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"Rule pack not found: {pack_path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Rule pack is not valid JSON: {pack_path}") from exc

    try:
        return RulePack.model_validate(payload)
    except ValidationError as exc:
        raise ValueError(f"Rule pack failed schema validation: {pack_path}") from exc


def load_default_rule_pack() -> RulePack:
    """Load the v1 residential pack shipped with the product."""
    return load_rule_pack(DEFAULT_PACK_PATH)
