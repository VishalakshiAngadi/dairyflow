from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.auth.decorators import org_required, role_required, get_current_membership, ADMIN_ROLES, MANAGER_ROLES, SALES_ROLES
from app.models.contacts import Customer, CustomerTypeEnum
from app.services.audit_service import log_action

customers_bp = Blueprint('customers', __name__, url_prefix='/customers')


@customers_bp.route('/')
@login_required
@org_required
@role_required(*SALES_ROLES)
def index():
    """List all customers."""
    membership = get_current_membership()
    org_id = membership.organization_id
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()

    query = Customer.query.filter_by(organization_id=org_id)
    if search:
        query = query.filter(Customer.name.ilike(f'%{search}%'))

    customers = query.order_by(Customer.name).paginate(page=page, per_page=20, error_out=False)
    return render_template('customers/list.html', customers=customers, search=search)


@customers_bp.route('/create', methods=['GET', 'POST'])
@login_required
@org_required
@role_required(*MANAGER_ROLES)
def create():
    """Create a new customer."""
    membership = get_current_membership()
    org_id = membership.organization_id

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        if not name:
            flash('Customer name is required.', 'danger')
            return render_template('customers/form.html', customer=None, customer_types=CustomerTypeEnum)

        try:
            ctype = CustomerTypeEnum(request.form.get('customer_type', 'retail'))
        except ValueError:
            ctype = CustomerTypeEnum.RETAIL

        customer = Customer(
            organization_id=org_id,
            name=name,
            phone=request.form.get('phone', '').strip(),
            email=request.form.get('email', '').strip(),
            address=request.form.get('address', '').strip(),
            gstin=request.form.get('gstin', '').strip() or None,
            customer_type=ctype,
        )
        db.session.add(customer)
        db.session.commit()
        log_action(current_user.id, org_id, 'Created customer', 'Customer', customer.id, name)
        flash(f'Customer "{name}" created.', 'success')
        return redirect(url_for('customers.index'))

    return render_template('customers/form.html', customer=None, customer_types=CustomerTypeEnum)


@customers_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@org_required
@role_required(*MANAGER_ROLES)
def edit(id):
    """Edit a customer."""
    membership = get_current_membership()
    customer = Customer.query.filter_by(id=id, organization_id=membership.organization_id).first_or_404()

    if request.method == 'POST':
        customer.name = request.form.get('name', '').strip()
        customer.phone = request.form.get('phone', '').strip()
        customer.email = request.form.get('email', '').strip()
        customer.address = request.form.get('address', '').strip()
        customer.gstin = request.form.get('gstin', '').strip() or None
        try:
            customer.customer_type = CustomerTypeEnum(request.form.get('customer_type', 'retail'))
        except ValueError:
            pass

        if not customer.name:
            flash('Customer name is required.', 'danger')
            return render_template('customers/form.html', customer=customer, customer_types=CustomerTypeEnum)

        db.session.commit()
        log_action(current_user.id, membership.organization_id, 'Updated customer', 'Customer', customer.id)
        flash(f'Customer "{customer.name}" updated.', 'success')
        return redirect(url_for('customers.index'))

    return render_template('customers/form.html', customer=customer, customer_types=CustomerTypeEnum)
