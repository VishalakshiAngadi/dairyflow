import enum
from datetime import datetime, timezone
from app.extensions import db


class NotificationTypeEnum(enum.Enum):
    LOW_STOCK = 'low_stock'
    EXPIRING_BATCH = 'expiring_batch'
    OUTSTANDING_CUSTOMER = 'outstanding_customer'
    OUTSTANDING_SUPPLIER = 'outstanding_supplier'
    SALES_DROP = 'sales_drop'
    GENERAL = 'general'


class Notification(db.Model):
    """Internal notification for a business."""
    __tablename__ = 'notifications'

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    title = db.Column(db.String(255), nullable=False)
    message = db.Column(db.Text, nullable=False)
    notification_type = db.Column(db.Enum(NotificationTypeEnum), default=NotificationTypeEnum.GENERAL)
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    entity_type = db.Column(db.String(50))
    entity_id = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    user = db.relationship('User', foreign_keys=[user_id])

    def __repr__(self):
        return f'<Notification {self.title}>'


class AuditLog(db.Model):
    """Audit trail for important actions."""
    __tablename__ = 'audit_logs'

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    action = db.Column(db.String(255), nullable=False)
    entity_type = db.Column(db.String(50))
    entity_id = db.Column(db.Integer)
    details = db.Column(db.Text)
    ip_address = db.Column(db.String(45))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    user = db.relationship('User', foreign_keys=[user_id])

    def __repr__(self):
        return f'<AuditLog {self.action}>'
