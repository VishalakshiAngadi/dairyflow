import enum
from datetime import datetime, timezone
from app.extensions import db


class CustomerTypeEnum(enum.Enum):
    RETAIL = 'retail'
    WHOLESALE = 'wholesale'
    DISTRIBUTOR = 'distributor'
    HOTEL_RESTAURANT = 'hotel_restaurant'
    OTHER = 'other'


class Customer(db.Model):
    """A customer of the dairy business."""
    __tablename__ = 'customers'

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id'), nullable=False, index=True)
    name = db.Column(db.String(255), nullable=False)
    phone = db.Column(db.String(20))
    email = db.Column(db.String(255))
    address = db.Column(db.Text)
    gstin = db.Column(db.String(20))
    customer_type = db.Column(db.Enum(CustomerTypeEnum), default=CustomerTypeEnum.RETAIL)
    total_purchases = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    outstanding_balance = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def __repr__(self):
        return f'<Customer {self.name}>'


class Supplier(db.Model):
    """A supplier to the dairy business."""
    __tablename__ = 'suppliers'

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id'), nullable=False, index=True)
    name = db.Column(db.String(255), nullable=False)
    contact_person = db.Column(db.String(255))
    phone = db.Column(db.String(20))
    email = db.Column(db.String(255))
    address = db.Column(db.Text)
    gstin = db.Column(db.String(20))
    payment_terms = db.Column(db.String(100))
    total_purchases = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    outstanding_amount = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def __repr__(self):
        return f'<Supplier {self.name}>'
