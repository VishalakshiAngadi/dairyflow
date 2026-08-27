from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.auth.decorators import org_required, role_required, get_current_membership, ADMIN_ROLES
from app.models.finance import Employee
from app.services.audit_service import log_action

employees_bp = Blueprint('employees', __name__, url_prefix='/employees')


@employees_bp.route('/')
@login_required
@org_required
@role_required(*ADMIN_ROLES)
def index():
    """List all employees."""
    membership = get_current_membership()
    org_id = membership.organization_id
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()

    query = Employee.query.filter_by(organization_id=org_id)
    if search:
        query = query.filter(Employee.name.ilike(f'%{search}%'))

    employees = query.order_by(Employee.name).paginate(page=page, per_page=20, error_out=False)
    return render_template('employees/list.html', employees=employees, search=search)


@employees_bp.route('/create', methods=['GET', 'POST'])
@login_required
@org_required
@role_required(*ADMIN_ROLES)
def create():
    """Create a new employee."""
    membership = get_current_membership()
    org_id = membership.organization_id

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        if not name:
            flash('Employee name is required.', 'danger')
            return render_template('employees/form.html', employee=None)

        join_date_str = request.form.get('join_date', '')
        try:
            join_date = datetime.strptime(join_date_str, '%Y-%m-%d').date() if join_date_str else None
        except ValueError:
            join_date = None

        employee = Employee(
            organization_id=org_id,
            name=name,
            phone=request.form.get('phone', '').strip(),
            email=request.form.get('email', '').strip(),
            role=request.form.get('role', '').strip(),
            salary=request.form.get('salary', 0, type=float),
            join_date=join_date,
        )
        db.session.add(employee)
        db.session.commit()
        log_action(current_user.id, org_id, 'Created employee', 'Employee', employee.id, name)
        flash(f'Employee "{name}" added.', 'success')
        return redirect(url_for('employees.index'))

    return render_template('employees/form.html', employee=None)


@employees_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@org_required
@role_required(*ADMIN_ROLES)
def edit(id):
    """Edit an employee."""
    membership = get_current_membership()
    employee = Employee.query.filter_by(id=id, organization_id=membership.organization_id).first_or_404()

    if request.method == 'POST':
        employee.name = request.form.get('name', '').strip()
        employee.phone = request.form.get('phone', '').strip()
        employee.email = request.form.get('email', '').strip()
        employee.role = request.form.get('role', '').strip()
        employee.salary = request.form.get('salary', 0, type=float)

        join_date_str = request.form.get('join_date', '')
        try:
            employee.join_date = datetime.strptime(join_date_str, '%Y-%m-%d').date() if join_date_str else None
        except ValueError:
            pass

        if not employee.name:
            flash('Employee name is required.', 'danger')
            return render_template('employees/form.html', employee=employee)

        db.session.commit()
        log_action(current_user.id, membership.organization_id, 'Updated employee', 'Employee', employee.id)
        flash(f'Employee "{employee.name}" updated.', 'success')
        return redirect(url_for('employees.index'))

    return render_template('employees/form.html', employee=employee)


@employees_bp.route('/<int:id>/toggle', methods=['POST'])
@login_required
@org_required
@role_required(*ADMIN_ROLES)
def toggle(id):
    """Toggle employee active/inactive."""
    membership = get_current_membership()
    employee = Employee.query.filter_by(id=id, organization_id=membership.organization_id).first_or_404()
    employee.is_active = not employee.is_active
    db.session.commit()
    status = 'activated' if employee.is_active else 'deactivated'
    flash(f'Employee "{employee.name}" {status}.', 'success')
    return redirect(url_for('employees.index'))
