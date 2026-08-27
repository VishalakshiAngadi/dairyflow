import enum
from datetime import datetime, timezone
from app.extensions import db


class UnitEnum(enum.Enum):
    LITRE = 'litre'
    ML = 'ml'
    KG = 'kg'
    GRAM = 'gram'
    PIECE = 'piece'
    PACKET = 'packet'
    BOX = 'box'


# Default dairy product categories
DEFAULT_CATEGORIES = [
    'Milk', 'Paneer', 'Butter', 'Ghee', 'Curd',
    'Cheese', 'Cream', 'Flavoured Milk', 'Buttermilk', 'Other'
]


class Category(db.Model):
    """Product category - each org gets defaults + custom ones."""
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id'), nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    is_default = db.Column(db.Boolean, default=False, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    products = db.relationship('Product', backref='category', lazy='dynamic')

    __table_args__ = (
        db.UniqueConstraint('organization_id', 'name', name='uq_org_category_name'),
    )

    def __repr__(self):
        return f'<Category {self.name}>'


class Product(db.Model):
    """A dairy product belonging to an organization."""
    __tablename__ = 'products'

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id'), nullable=False, index=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    name = db.Column(db.String(255), nullable=False)
    sku = db.Column(db.String(50))
    unit = db.Column(db.Enum(UnitEnum), nullable=False, default=UnitEnum.LITRE)
    purchase_price = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    selling_price = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    tax_rate = db.Column(db.Numeric(5, 2), nullable=False, default=0)  # GST percentage
    current_stock = db.Column(db.Numeric(12, 3), nullable=False, default=0)
    min_stock_level = db.Column(db.Numeric(12, 3), nullable=False, default=0)
    opening_stock = db.Column(db.Numeric(12, 3), nullable=False, default=0)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    sale_items = db.relationship('SaleItem', backref='product', lazy='dynamic')
    purchase_items = db.relationship('PurchaseItem', backref='product', lazy='dynamic')
    inventory_transactions = db.relationship('InventoryTransaction', backref='product', lazy='dynamic')
    batches = db.relationship('Batch', backref='product', lazy='dynamic')

    __table_args__ = (
        db.UniqueConstraint('organization_id', 'sku', name='uq_org_product_sku'),
    )

    @property
    def stock_status(self):
        """Return stock status: healthy, low, or out_of_stock."""
        if self.current_stock <= 0:
            return 'out_of_stock'
        elif self.current_stock <= self.min_stock_level:
            return 'low_stock'
        return 'healthy'

    @property
    def stock_value(self):
        """Current stock value at purchase price."""
        return float(self.current_stock) * float(self.purchase_price)

    def __repr__(self):
        return f'<Product {self.name}>'
