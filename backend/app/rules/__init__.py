"""Default rule pack and loader.

Rules are data. Changing a threshold is a pack change, not a code change.
"""

from app.rules.loader import DEFAULT_PACK_PATH, load_default_rule_pack, load_rule_pack

__all__ = [
    "DEFAULT_PACK_PATH",
    "load_default_rule_pack",
    "load_rule_pack",
]
