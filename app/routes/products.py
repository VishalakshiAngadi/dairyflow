from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.auth.decorators import org_required, role_required, get_current_membership, ADMIN_ROLES, MANAGER_ROLES, SALES_ROLES
from app.models.product import Product, Category, UnitEnum, DEFAULT_CATEGORIES
from app.models.user import RoleEnum
from app.services.audit_service import log_action

products_bp = Blueprint('products', __name__, url_prefix='/products')


@products_bp.route('/')
@login_required
@org_required
@role_required(*SALES_ROLES)
def index():
    """List all products with pagination."""
    membership = get_current_membership()
    org_id = membership.organization_id

    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()
    category_id = request.args.get('category', type=int)
    status = request.args.get('status', '')

    query = Product.query.filter_by(organization_id=org_id)

    if search:
        query = query.filter(Product.name.ilike(f'%{search}%'))
    if category_id:
        query = query.filter_by(category_id=category_id)
    if status == 'active':
        query = query.filter_by(is_active=True)
    elif status == 'inactive':
        query = query.filter_by(is_active=False)

    products = query.order_by(Product.name).paginate(page=page, per_page=20, error_out=False)
    categories = Category.query.filter_by(organization_id=org_id, is_active=True).order_by(Category.name).all()

    return render_template('products/list.html',
        products=products,
        categories=categories,
        search=search,
        selected_category=category_id,
        selected_status=status,
    )


@products_bp.route('/create', methods=['GET', 'POST'])
@login_required
@org_required
@role_required(*ADMIN_ROLES)
def create():
    """Create a new product."""
    membership = get_current_membership()
    org_id = membership.organization_id

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        category_id = request.form.get('category_id', type=int)
        sku = request.form.get('sku', '').strip() or None
        unit = request.form.get('unit', 'litre')
        purchase_price = request.form.get('purchase_price', 0, type=float)
        selling_price = request.form.get('selling_price', 0, type=float)
        tax_rate = request.form.get('tax_rate', 0, type=float)
        opening_stock = request.form.get('opening_stock', 0, type=float)
        min_stock_level = request.form.get('min_stock_level', 0, type=float)

        if not name:
            flash('Product name is required.', 'danger')
            categories = Category.query.filter_by(organization_id=org_id, is_active=True).all()
            return render_template('products/form.html', categories=categories, units=UnitEnum, product=None)

        # Check SKU uniqueness within org
        if sku:
            existing = Product.query.filter_by(organization_id=org_id, sku=sku).first()
            if existing:
                flash('A product with this SKU already exists.', 'danger')
                categories = Category.query.filter_by(organization_id=org_id, is_active=True).all()
                return render_template('products/form.html', categories=categories, units=UnitEnum, product=None)

        try:
            unit_enum = UnitEnum(unit)
        except ValueError:
            unit_enum = UnitEnum.LITRE

        product = Product(
            organization_id=org_id,
            name=name,
            category_id=category_id,
            sku=sku,
            unit=unit_enum,
            purchase_price=purchase_price,
            selling_price=selling_price,
            tax_rate=tax_rate,
            opening_stock=opening_stock,
            current_stock=opening_stock,
            min_stock_level=min_stock_level,
        )
        db.session.add(product)
        db.session.commit()

        log_action(current_user.id, org_id, 'Created product', 'Product', product.id, product.name)
        flash(f'Product "{name}" created successfully.', 'success')
        return redirect(url_for('products.index'))

    categories = Category.query.filter_by(organization_id=org_id, is_active=True).order_by(Category.name).all()
    return render_template('products/form.html', categories=categories, units=UnitEnum, product=None)


@products_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@org_required
@role_required(*ADMIN_ROLES)
def edit(id):
    """Edit a product."""
    membership = get_current_membership()
    org_id = membership.organization_id

    product = Product.query.filter_by(id=id, organization_id=org_id).first_or_404()

    if request.method == 'POST':
        product.name = request.form.get('name', '').strip()
        product.category_id = request.form.get('category_id', type=int)
        new_sku = request.form.get('sku', '').strip() or None
        product.unit = UnitEnum(request.form.get('unit', 'litre'))
        product.purchase_price = request.form.get('purchase_price', 0, type=float)
        product.selling_price = request.form.get('selling_price', 0, type=float)
        product.tax_rate = request.form.get('tax_rate', 0, type=float)
        product.min_stock_level = request.form.get('min_stock_level', 0, type=float)

        # Check SKU uniqueness
        if new_sku and new_sku != product.sku:
            existing = Product.query.filter_by(organization_id=org_id, sku=new_sku).first()
            if existing:
                flash('A product with this SKU already exists.', 'danger')
                categories = Category.query.filter_by(organization_id=org_id, is_active=True).all()
                return render_template('products/form.html', categories=categories, units=UnitEnum, product=product)
        product.sku = new_sku

        if not product.name:
            flash('Product name is required.', 'danger')
            categories = Category.query.filter_by(organization_id=org_id, is_active=True).all()
            return render_template('products/form.html', categories=categories, units=UnitEnum, product=product)

        db.session.commit()
        log_action(current_user.id, org_id, 'Updated product', 'Product', product.id, product.name)
        flash(f'Product "{product.name}" updated.', 'success')
        return redirect(url_for('products.index'))

    categories = Category.query.filter_by(organization_id=org_id, is_active=True).order_by(Category.name).all()
    return render_template('products/form.html', categories=categories, units=UnitEnum, product=product)


@products_bp.route('/<int:id>/toggle', methods=['POST'])
@login_required
@org_required
@role_required(*ADMIN_ROLES)
def toggle(id):
    """Toggle product active/inactive status."""
    membership = get_current_membership()
    org_id = membership.organization_id
    product = Product.query.filter_by(id=id, organization_id=org_id).first_or_404()
    product.is_active = not product.is_active
    db.session.commit()
    status = 'activated' if product.is_active else 'deactivated'
    log_action(current_user.id, org_id, f'Product {status}', 'Product', product.id)
    flash(f'Product "{product.name}" {status}.', 'success')
    return redirect(url_for('products.index'))


@products_bp.route('/categories', methods=['GET', 'POST'])
@login_required
@org_required
@role_required(*ADMIN_ROLES)
def categories():
    """Manage product categories."""
    membership = get_current_membership()
    org_id = membership.organization_id

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        if name:
            existing = Category.query.filter_by(organization_id=org_id, name=name).first()
            if existing:
                flash('Category already exists.', 'warning')
            else:
                cat = Category(organization_id=org_id, name=name, is_default=False)
                db.session.add(cat)
                db.session.commit()
                log_action(current_user.id, org_id, 'Created category', 'Category', cat.id, name)
                flash(f'Category "{name}" created.', 'success')
        return redirect(url_for('products.categories'))

    cats = Category.query.filter_by(organization_id=org_id).order_by(Category.name).all()
    return render_template('products/categories.html', categories=cats)
