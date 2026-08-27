import enum
from datetime import datetime, timezone
from app.extensions import db


class PaymentMethodEnum(enum.Enum):
    CASH = 'cash'
    UPI = 'upi'
    CARD = 'card'
    BANK_TRANSFER = 'bank_transfer'
    CREDIT = 'credit'


class PaymentStatusEnum(enum.Enum):
    PAID = 'paid'
    PARTIAL = 'partial'
    UNPAID = 'unpaid'


class Sale(db.Model):
    """A sale transaction."""
    __tablename__ = 'sales'

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id'), nullable=False, index=True)
    invoice_number = db.Column(db.String(50), nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=True)
    sale_date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    subtotal = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    tax_amount = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    discount_amount = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    total_amount = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    payment_method = db.Column(db.Enum(PaymentMethodEnum), default=PaymentMethodEnum.CASH)
    payment_status = db.Column(db.Enum(PaymentStatusEnum), default=PaymentStatusEnum.PAID)
    amount_paid = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    notes = db.Column(db.Text)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    items = db.relationship('SaleItem', backref='sale', lazy='select', cascade='all, delete-orphan')
    customer = db.relationship('Customer', backref='sales')
    creator = db.relationship('User', foreign_keys=[created_by])

    __table_args__ = (
        db.UniqueConstraint('organization_id', 'invoice_number', name='uq_org_invoice_number'),
    )

    @property
    def outstanding_amount(self):
        return float(self.total_amount) - float(self.amount_paid)

    def __repr__(self):
        return f'<Sale {self.invoice_number}>'


class SaleItem(db.Model):
    """Individual line item in a sale."""
    __tablename__ = 'sale_items'

    id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.Integer, db.ForeignKey('sales.id'), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Numeric(12, 3), nullable=False)
    unit_price = db.Column(db.Numeric(12, 2), nullable=False)
    tax_rate = db.Column(db.Numeric(5, 2), nullable=False, default=0)
    tax_amount = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    discount = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    total = db.Column(db.Numeric(14, 2), nullable=False, default=0)

    def __repr__(self):
        return f'<SaleItem product={self.product_id} qty={self.quantity}>'
