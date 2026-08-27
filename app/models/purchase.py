from datetime import datetime, timezone
from app.extensions import db
from app.models.sales import PaymentStatusEnum


class Purchase(db.Model):
    """A purchase from a supplier."""
    __tablename__ = 'purchases'

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id'), nullable=False, index=True)
    purchase_number = db.Column(db.String(50), nullable=False)
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id'), nullable=True)
    purchase_date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    subtotal = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    tax_amount = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    total_amount = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    payment_status = db.Column(db.Enum(PaymentStatusEnum), default=PaymentStatusEnum.UNPAID)
    amount_paid = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    notes = db.Column(db.Text)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    items = db.relationship('PurchaseItem', backref='purchase', lazy='select', cascade='all, delete-orphan')
    supplier = db.relationship('Supplier', backref='purchases')
    creator = db.relationship('User', foreign_keys=[created_by])

    __table_args__ = (
        db.UniqueConstraint('organization_id', 'purchase_number', name='uq_org_purchase_number'),
    )

    @property
    def outstanding_amount(self):
        return float(self.total_amount) - float(self.amount_paid)

    def __repr__(self):
        return f'<Purchase {self.purchase_number}>'


class PurchaseItem(db.Model):
    """Individual line item in a purchase."""
    __tablename__ = 'purchase_items'

    id = db.Column(db.Integer, primary_key=True)
    purchase_id = db.Column(db.Integer, db.ForeignKey('purchases.id'), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Numeric(12, 3), nullable=False)
    unit_price = db.Column(db.Numeric(12, 2), nullable=False)
    tax_rate = db.Column(db.Numeric(5, 2), nullable=False, default=0)
    tax_amount = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    total = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    batch_number = db.Column(db.String(50))
    manufacturing_date = db.Column(db.Date)
    expiry_date = db.Column(db.Date)

    def __repr__(self):
        return f'<PurchaseItem product={self.product_id} qty={self.quantity}>'
