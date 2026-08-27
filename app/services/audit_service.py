from flask import request as flask_request
from app.extensions import db
from app.models.system import AuditLog


def log_action(user_id, org_id, action, entity_type=None, entity_id=None, details=None):
    """Record an audit log entry."""
    try:
        ip_address = flask_request.remote_addr if flask_request else None
    except RuntimeError:
        ip_address = None

    log = AuditLog(
        organization_id=org_id,
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details,
        ip_address=ip_address,
    )
    db.session.add(log)
    db.session.commit()
