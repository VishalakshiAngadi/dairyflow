from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.auth.decorators import org_required, role_required, get_current_membership, INVENTORY_ROLES, ADMIN_ROLES
from app.models.product import Product, Category
from app.models.inventory import InventoryTransaction, Batch, TransactionTypeEnum
from app.services.inventory_service import adjust_stock
from app.services.audit_service import log_action

inventory_bp = Blueprint('inventory', __name__, url_prefix='/inventory')


@inventory_bp.route('/')
@login_required
@org_required
@role_required(*INVENTORY_ROLES)
def index():
    """Inventory overview with stock statuses."""
    membership = get_current_membership()
    org_id = membership.organization_id

    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()
    category_id = request.args.get('category', type=int)
    status = request.args.get('status', '')

    query = Product.query.filter_by(organization_id=org_id, is_active=True)

    if search:
        query = query.filter(Product.name.ilike(f'%{search}%'))
    if category_id:
        query = query.filter_by(category_id=category_id)

    products = query.order_by(Product.name).paginate(page=page, per_page=20, error_out=False)
    categories = Category.query.filter_by(organization_id=org_id, is_active=True).order_by(Category.name).all()

    # Filter by status in Python (stock_status is a property)
    if status:
        all_products = query.all()
        filtered = [p for p in all_products if p.stock_status == status]
        # Create a simple pagination-like structure
        class FakePagination:
            def __init__(self, items):
                self.items = items
                self.has_prev = False
                self.has_next = False
                self.page = 1
                self.pages = 1
                self.total = len(items)
            def iter_pages(self):
                return [1]
        products = FakePagination(filtered)

    return render_template('inventory/index.html',
        products=products,
        categories=categories,
        search=search,
        selected_category=category_id,
        selected_status=status,
    )


@inventory_bp.route('/adjust/<int:product_id>', methods=['GET', 'POST'])
@login_required
@org_required
@role_required(*INVENTORY_ROLES)
def adjust(product_id):
    """Manual stock adjustment."""
    membership = get_current_membership()
    org_id = membership.organization_id

    product = Product.query.filter_by(id=product_id, organization_id=org_id).first_or_404()

    if request.method == 'POST':
        quantity = request.form.get('quantity', 0, type=float)
        adjustment_type = request.form.get('type', 'adjustment')
        notes = request.form.get('notes', '').strip()

        try:
            tx_type = TransactionTypeEnum(adjustment_type)
        except ValueError:
            tx_type = TransactionTypeEnum.ADJUSTMENT

        # For damaged/expired, quantity should reduce stock (negative)
        if tx_type in (TransactionTypeEnum.DAMAGED, TransactionTypeEnum.EXPIRED):
            quantity = -abs(quantity)
        elif tx_type == TransactionTypeEnum.RETURN:
            quantity = abs(quantity)

        try:
            adjust_stock(org_id, product_id, quantity, tx_type, notes, current_user.id)
            db.session.commit()
            log_action(current_user.id, org_id, f'Stock adjustment ({tx_type.value})', 'Product', product_id, f'qty: {quantity}')
            flash(f'Stock adjusted for "{product.name}".', 'success')
        except ValueError as e:
            flash(str(e), 'danger')

        return redirect(url_for('inventory.index'))

    return render_template('inventory/adjust.html', product=product)


@inventory_bp.route('/transactions')
@login_required
@org_required
@role_required(*INVENTORY_ROLES)
def transactions():
    """Inventory transaction history."""
    membership = get_current_membership()
    org_id = membership.organization_id

    page = request.args.get('page', 1, type=int)
    product_id = request.args.get('product_id', type=int)

    query = InventoryTransaction.query.filter_by(organization_id=org_id)
    if product_id:
        query = query.filter_by(product_id=product_id)

    txns = query.order_by(InventoryTransaction.created_at.desc()).paginate(page=page, per_page=20, error_out=False)
    products = Product.query.filter_by(organization_id=org_id, is_active=True).order_by(Product.name).all()

    return render_template('inventory/transactions.html', transactions=txns, products=products, selected_product=product_id)


@inventory_bp.route('/batches')
@login_required
@org_required
@role_required(*INVENTORY_ROLES)
def batches():
    """View product batches for perishable items."""
    membership = get_current_membership()
    org_id = membership.organization_id

    page = request.args.get('page', 1, type=int)
    batches = Batch.query.filter_by(
        organization_id=org_id,
        is_active=True
    ).order_by(Batch.expiry_date.asc().nullslast()).paginate(page=page, per_page=20, error_out=False)

    return render_template('inventory/batches.html', batches=batches)
