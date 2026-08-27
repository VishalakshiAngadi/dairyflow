import enum
from datetime import datetime, timezone
from app.extensions import db


class ExpenseCategoryEnum(enum.Enum):
    ELECTRICITY = 'electricity'
    TRANSPORTATION = 'transportation'
    PACKAGING = 'packaging'
    SALARIES = 'salaries'
    RENT = 'rent'
    MAINTENANCE = 'maintenance'
    EQUIPMENT = 'equipment'
    MARKETING = 'marketing'
    OTHER = 'other'


class Employee(db.Model):
    """An employee of the dairy business."""
    __tablename__ = 'employees'

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id'), nullable=False, index=True)
    name = db.Column(db.String(255), nullable=False)
    phone = db.Column(db.String(20))
    email = db.Column(db.String(255))
    role = db.Column(db.String(100))
    salary = db.Column(db.Numeric(12, 2), default=0)
    join_date = db.Column(db.Date)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def __repr__(self):
        return f'<Employee {self.name}>'


class Expense(db.Model):
    """A business expense."""
    __tablename__ = 'expenses'

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id'), nullable=False, index=True)
    category = db.Column(db.Enum(ExpenseCategoryEnum), nullable=False, default=ExpenseCategoryEnum.OTHER)
    description = db.Column(db.Text)
    amount = db.Column(db.Numeric(14, 2), nullable=False, default=0)
    expense_date = db.Column(db.Date, nullable=False)
    payment_method = db.Column(db.String(50), default='cash')
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    creator = db.relationship('User', foreign_keys=[created_by])

    def __repr__(self):
        return f'<Expense {self.category.value} ₹{self.amount}>'
