from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.auth.decorators import org_required, role_required, get_current_membership, ADMIN_ROLES, MANAGER_ROLES
from app.models.finance import Expense, ExpenseCategoryEnum
from app.services.audit_service import log_action

expenses_bp = Blueprint('expenses', __name__, url_prefix='/expenses')


@expenses_bp.route('/')
@login_required
@org_required
@role_required(*MANAGER_ROLES)
def index():
    """List all expenses."""
    membership = get_current_membership()
    org_id = membership.organization_id
    page = request.args.get('page', 1, type=int)
    category = request.args.get('category', '')

    query = Expense.query.filter_by(organization_id=org_id)
    if category:
        try:
            query = query.filter(Expense.category == ExpenseCategoryEnum(category))
        except ValueError:
            pass

    expenses = query.order_by(Expense.expense_date.desc()).paginate(page=page, per_page=20, error_out=False)
    return render_template('expenses/list.html', expenses=expenses,
                           categories=ExpenseCategoryEnum, selected_category=category)


@expenses_bp.route('/create', methods=['GET', 'POST'])
@login_required
@org_required
@role_required(*MANAGER_ROLES)
def create():
    """Create a new expense."""
    membership = get_current_membership()
    org_id = membership.organization_id

    if request.method == 'POST':
        try:
            cat = ExpenseCategoryEnum(request.form.get('category', 'other'))
        except ValueError:
            cat = ExpenseCategoryEnum.OTHER

        date_str = request.form.get('expense_date', '')
        try:
            expense_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            expense_date = datetime.utcnow().date()

        amount = request.form.get('amount', 0, type=float)
        if amount <= 0:
            flash('Amount must be greater than zero.', 'danger')
            return render_template('expenses/form.html', expense=None, categories=ExpenseCategoryEnum)

        expense = Expense(
            organization_id=org_id,
            category=cat,
            description=request.form.get('description', '').strip(),
            amount=amount,
            expense_date=expense_date,
            payment_method=request.form.get('payment_method', 'cash'),
            created_by=current_user.id,
        )
        db.session.add(expense)
        db.session.commit()
        log_action(current_user.id, org_id, 'Created expense', 'Expense', expense.id)
        flash('Expense recorded.', 'success')
        return redirect(url_for('expenses.index'))

    return render_template('expenses/form.html', expense=None, categories=ExpenseCategoryEnum)


@expenses_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@org_required
@role_required(*MANAGER_ROLES)
def edit(id):
    """Edit an expense."""
    membership = get_current_membership()
    expense = Expense.query.filter_by(id=id, organization_id=membership.organization_id).first_or_404()

    if request.method == 'POST':
        try:
            expense.category = ExpenseCategoryEnum(request.form.get('category', 'other'))
        except ValueError:
            pass

        date_str = request.form.get('expense_date', '')
        try:
            expense.expense_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            pass

        expense.description = request.form.get('description', '').strip()
        expense.amount = request.form.get('amount', 0, type=float)
        expense.payment_method = request.form.get('payment_method', 'cash')

        db.session.commit()
        log_action(current_user.id, membership.organization_id, 'Updated expense', 'Expense', expense.id)
        flash('Expense updated.', 'success')
        return redirect(url_for('expenses.index'))

    return render_template('expenses/form.html', expense=expense, categories=ExpenseCategoryEnum)


@expenses_bp.route('/<int:id>/delete', methods=['POST'])
@login_required
@org_required
@role_required(*ADMIN_ROLES)
def delete(id):
    """Delete an expense."""
    membership = get_current_membership()
    expense = Expense.query.filter_by(id=id, organization_id=membership.organization_id).first_or_404()
    db.session.delete(expense)
    db.session.commit()
    log_action(current_user.id, membership.organization_id, 'Deleted expense', 'Expense', id)
    flash('Expense deleted.', 'success')
    return redirect(url_for('expenses.index'))
