import enum
from datetime import datetime, timezone
from app.extensions import db


class TransactionTypeEnum(enum.Enum):
    PURCHASE = 'purchase'
    SALE = 'sale'
    ADJUSTMENT = 'adjustment'
    DAMAGED = 'damaged'
    EXPIRED = 'expired'
    RETURN = 'return'


class InventoryTransaction(db.Model):
    """Records every stock movement for audit trail."""
    __tablename__ = 'inventory_transactions'

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id'), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False, index=True)
    transaction_type = db.Column(db.Enum(TransactionTypeEnum), nullable=False)
    quantity = db.Column(db.Numeric(12, 3), nullable=False)  # positive = in, negative = out
    previous_stock = db.Column(db.Numeric(12, 3), nullable=False, default=0)
    new_stock = db.Column(db.Numeric(12, 3), nullable=False, default=0)
    reference_type = db.Column(db.String(50))  # 'sale', 'purchase', etc.
    reference_id = db.Column(db.Integer)  # ID of the sale/purchase
    batch_number = db.Column(db.String(50))
    notes = db.Column(db.Text)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    creator = db.relationship('User', foreign_keys=[created_by])

    def __repr__(self):
        return f'<InventoryTransaction {self.transaction_type.value} qty={self.quantity}>'


class Batch(db.Model):
    """Tracks product batches for perishable dairy items."""
    __tablename__ = 'batches'

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id'), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False, index=True)
    batch_number = db.Column(db.String(50), nullable=False)
    quantity = db.Column(db.Numeric(12, 3), nullable=False, default=0)
    remaining_quantity = db.Column(db.Numeric(12, 3), nullable=False, default=0)
    manufacturing_date = db.Column(db.Date)
    expiry_date = db.Column(db.Date)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    __table_args__ = (
        db.UniqueConstraint('organization_id', 'batch_number', name='uq_org_batch_number'),
    )

    @property
    def is_expired(self):
        """Check if batch has expired."""
        if self.expiry_date:
            return datetime.now(timezone.utc).date() > self.expiry_date
        return False

    @property
    def days_until_expiry(self):
        """Days until expiry, negative if already expired."""
        if self.expiry_date:
            delta = self.expiry_date - datetime.now(timezone.utc).date()
            return delta.days
        return None

    def __repr__(self):
        return f'<Batch {self.batch_number}>'
