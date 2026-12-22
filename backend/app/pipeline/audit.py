"""Build pipeline audit-event drafts.

Persistence of these drafts is owned by the API slice. Stages call this
writer so every auto-change uses the same actor and entity shape.
"""

from __future__ import annotations

from typing import Any

from app.contracts.enums import AuditActor, EntityType
from app.contracts.types import AuditEventDraft


def audit_event(
    *,
    actor_detail: str,
    entity_type: EntityType,
    entity_key: str,
    reason: str,
    field: str | None = None,
    old_value: Any = None,
    new_value: Any = None,
    rule_id: str | None = None,
    actor: AuditActor = AuditActor.PIPELINE,
) -> AuditEventDraft:
    """Return one audit draft for an automatic pipeline change."""
    return AuditEventDraft(
        actor=actor,
        actor_detail=actor_detail,
        entity_type=entity_type,
        entity_key=entity_key,
        field=field,
        old_value=old_value,
        new_value=new_value,
        reason=reason,
        rule_id=rule_id,
    )
