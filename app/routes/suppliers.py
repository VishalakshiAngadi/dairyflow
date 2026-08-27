from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.auth.decorators import org_required, role_required, get_current_membership, ADMIN_ROLES, MANAGER_ROLES
from app.models.contacts import Supplier
from app.services.audit_service import log_action

suppliers_bp = Blueprint('suppliers', __name__, url_prefix='/suppliers')


@suppliers_bp.route('/')
@login_required
@org_required
@role_required(*MANAGER_ROLES)
def index():
    """List all suppliers."""
    membership = get_current_membership()
    org_id = membership.organization_id
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()

    query = Supplier.query.filter_by(organization_id=org_id)
    if search:
        query = query.filter(Supplier.name.ilike(f'%{search}%'))

    suppliers = query.order_by(Supplier.name).paginate(page=page, per_page=20, error_out=False)
    return render_template('suppliers/list.html', suppliers=suppliers, search=search)


@suppliers_bp.route('/create', methods=['GET', 'POST'])
@login_required
@org_required
@role_required(*ADMIN_ROLES)
def create():
    """Create a new supplier."""
    membership = get_current_membership()
    org_id = membership.organization_id

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        if not name:
            flash('Supplier name is required.', 'danger')
            return render_template('suppliers/form.html', supplier=None)

        supplier = Supplier(
            organization_id=org_id,
            name=name,
            contact_person=request.form.get('contact_person', '').strip(),
            phone=request.form.get('phone', '').strip(),
            email=request.form.get('email', '').strip(),
            address=request.form.get('address', '').strip(),
            gstin=request.form.get('gstin', '').strip() or None,
            payment_terms=request.form.get('payment_terms', '').strip(),
        )
        db.session.add(supplier)
        db.session.commit()
        log_action(current_user.id, org_id, 'Created supplier', 'Supplier', supplier.id, name)
        flash(f'Supplier "{name}" created.', 'success')
        return redirect(url_for('suppliers.index'))

    return render_template('suppliers/form.html', supplier=None)


@suppliers_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@org_required
@role_required(*ADMIN_ROLES)
def edit(id):
    """Edit a supplier."""
    membership = get_current_membership()
    supplier = Supplier.query.filter_by(id=id, organization_id=membership.organization_id).first_or_404()

    if request.method == 'POST':
        supplier.name = request.form.get('name', '').strip()
        supplier.contact_person = request.form.get('contact_person', '').strip()
        supplier.phone = request.form.get('phone', '').strip()
        supplier.email = request.form.get('email', '').strip()
        supplier.address = request.form.get('address', '').strip()
        supplier.gstin = request.form.get('gstin', '').strip() or None
        supplier.payment_terms = request.form.get('payment_terms', '').strip()

        if not supplier.name:
            flash('Supplier name is required.', 'danger')
            return render_template('suppliers/form.html', supplier=supplier)

        db.session.commit()
        log_action(current_user.id, membership.organization_id, 'Updated supplier', 'Supplier', supplier.id)
        flash(f'Supplier "{supplier.name}" updated.', 'success')
        return redirect(url_for('suppliers.index'))

    return render_template('suppliers/form.html', supplier=supplier)
