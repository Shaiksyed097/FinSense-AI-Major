"""Application audit logging."""

from backend.database.models import AuditLog


def record_audit(
    session,
    action,
    user_id=None,
    entity_type=None,
    entity_id=None,
    details=None,
):

    entry = AuditLog(

        user_id=user_id,

        action=action,

        entity_type=entity_type,

        entity_id=entity_id,

        details=details or {},
    )

    session.add(entry)

    return entry
