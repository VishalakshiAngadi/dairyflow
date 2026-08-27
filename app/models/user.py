import enum
from datetime import datetime, timezone
from flask_login import UserMixin
from app.extensions import db


class RoleEnum(enum.Enum):
    OWNER = 'owner'
    ADMIN = 'admin'
    MANAGER = 'manager'
    SALES_STAFF = 'sales_staff'
    INVENTORY_STAFF = 'inventory_staff'


class BusinessTypeEnum(enum.Enum):
    DAIRY_FARM = 'dairy_farm'
    MILK_SHOP = 'milk_shop'
    DISTRIBUTOR = 'distributor'
    RETAILER = 'retailer'
    PROCESSOR = 'processor'
    OTHER = 'other'


class User(UserMixin, db.Model):
    """User account linked to Google OAuth."""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    google_id = db.Column(db.String(255), unique=True, nullable=False, index=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    name = db.Column(db.String(255), nullable=False)
    avatar_url = db.Column(db.String(500))
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    last_login = db.Column(db.DateTime)

    # Relationships
    memberships = db.relationship('Membership', back_populates='user', lazy='dynamic')

    def get_active_membership(self):
        """Get the user's active membership."""
        return Membership.query.filter_by(
            user_id=self.id,
            is_active=True
        ).first()

    def get_organization(self):
        """Get the user's current organization."""
        membership = self.get_active_membership()
        return membership.organization if membership else None

    def get_role(self):
        """Get the user's role in their organization."""
        membership = self.get_active_membership()
        return membership.role if membership else None

    def has_role(self, *roles):
        """Check if user has any of the specified roles."""
        membership = self.get_active_membership()
        if not membership:
            return False
        return membership.role in roles

    def __repr__(self):
        return f'<User {self.email}>'


class Organization(db.Model):
    """A dairy business / tenant."""
    __tablename__ = 'organizations'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    business_type = db.Column(db.Enum(BusinessTypeEnum), nullable=False, default=BusinessTypeEnum.DAIRY_FARM)
    address = db.Column(db.Text)
    phone = db.Column(db.String(20))
    email = db.Column(db.String(255))
    gstin = db.Column(db.String(20))
    owner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    owner = db.relationship('User', foreign_keys=[owner_id])
    memberships = db.relationship('Membership', back_populates='organization', lazy='dynamic')
    categories = db.relationship('Category', backref='organization', lazy='dynamic')
    products = db.relationship('Product', backref='organization', lazy='dynamic')
    customers = db.relationship('Customer', backref='organization', lazy='dynamic')
    suppliers = db.relationship('Supplier', backref='organization', lazy='dynamic')
    sales = db.relationship('Sale', backref='organization', lazy='dynamic')
    purchases = db.relationship('Purchase', backref='organization', lazy='dynamic')
    expenses = db.relationship('Expense', backref='organization', lazy='dynamic')
    employees = db.relationship('Employee', backref='organization', lazy='dynamic')
    notifications = db.relationship('Notification', backref='organization', lazy='dynamic')
    audit_logs = db.relationship('AuditLog', backref='organization', lazy='dynamic')

    def __repr__(self):
        return f'<Organization {self.name}>'


class Membership(db.Model):
    """Links a user to an organization with a specific role."""
    __tablename__ = 'memberships'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id'), nullable=False, index=True)
    role = db.Column(db.Enum(RoleEnum), nullable=False, default=RoleEnum.SALES_STAFF)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    user = db.relationship('User', back_populates='memberships')
    organization = db.relationship('Organization', back_populates='memberships')

    # Unique constraint: user can only have one membership per org
    __table_args__ = (
        db.UniqueConstraint('user_id', 'organization_id', name='uq_user_organization'),
    )

    def __repr__(self):
        return f'<Membership user={self.user_id} org={self.organization_id} role={self.role}>'
