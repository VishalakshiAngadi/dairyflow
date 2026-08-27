from datetime import datetime
from flask import Blueprint, render_template, request, Response
from flask_login import login_required
from app.auth.decorators import org_required, role_required, get_current_membership, MANAGER_ROLES
from app.models.product import Product, Category
from app.models.contacts import Customer, Supplier
from app.models.finance import ExpenseCategoryEnum
from app.services.report_service import (
    get_sales_report, get_purchase_report, get_inventory_report,
    get_expense_report, get_tax_report,
    export_sales_csv, export_inventory_csv, export_expenses_csv,
)
from app.services.financial_service import calculate_profit_loss

reports_bp = Blueprint('reports', __name__, url_prefix='/reports')


@reports_bp.route('/')
@login_required
@org_required
@role_required(*MANAGER_ROLES)
def index():
    """Reports hub page."""
    return render_template('reports/index.html')


@reports_bp.route('/sales')
@login_required
@org_required
@role_required(*MANAGER_ROLES)
def sales():
    """Sales report."""
    membership = get_current_membership()
    org_id = membership.organization_id

    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    product_id = request.args.get('product_id')
    category_id = request.args.get('category_id')
    customer_id = request.args.get('customer_id')
    export = request.args.get('export', '')

    sd = datetime.strptime(start_date, '%Y-%m-%d') if start_date else None
    ed = datetime.strptime(end_date, '%Y-%m-%d') if end_date else None

    sales_data = get_sales_report(org_id, sd, ed, product_id, category_id, customer_id)

    if export == 'csv':
        csv_data = export_sales_csv(sales_data)
        return Response(
            csv_data,
            mimetype='text/csv',
            headers={'Content-Disposition': 'attachment; filename=sales_report.csv'}
        )

    products = Product.query.filter_by(organization_id=org_id, is_active=True).all()
    categories = Category.query.filter_by(organization_id=org_id, is_active=True).all()
    customers = Customer.query.filter_by(organization_id=org_id, is_active=True).all()

    return render_template('reports/sales.html',
        sales=sales_data, products=products, categories=categories, customers=customers,
        start_date=start_date, end_date=end_date,
        selected_product=product_id, selected_category=category_id, selected_customer=customer_id,
    )


@reports_bp.route('/purchases')
@login_required
@org_required
@role_required(*MANAGER_ROLES)
def purchases():
    """Purchases report."""
    membership = get_current_membership()
    org_id = membership.organization_id

    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    supplier_id = request.args.get('supplier_id')

    sd = datetime.strptime(start_date, '%Y-%m-%d') if start_date else None
    ed = datetime.strptime(end_date, '%Y-%m-%d') if end_date else None

    purchases_data = get_purchase_report(org_id, sd, ed, supplier_id)
    suppliers = Supplier.query.filter_by(organization_id=org_id, is_active=True).all()

    return render_template('reports/purchases.html',
        purchases=purchases_data, suppliers=suppliers,
        start_date=start_date, end_date=end_date, selected_supplier=supplier_id,
    )


@reports_bp.route('/inventory')
@login_required
@org_required
@role_required(*MANAGER_ROLES)
def inventory():
    """Inventory report."""
    membership = get_current_membership()
    org_id = membership.organization_id

    category_id = request.args.get('category_id')
    export = request.args.get('export', '')

    products = get_inventory_report(org_id, category_id)

    if export == 'csv':
        csv_data = export_inventory_csv(products)
        return Response(
            csv_data,
            mimetype='text/csv',
            headers={'Content-Disposition': 'attachment; filename=inventory_report.csv'}
        )

    categories = Category.query.filter_by(organization_id=org_id, is_active=True).all()
    return render_template('reports/inventory.html',
        products=products, categories=categories, selected_category=category_id)


@reports_bp.route('/expenses')
@login_required
@org_required
@role_required(*MANAGER_ROLES)
def expenses():
    """Expense report."""
    membership = get_current_membership()
    org_id = membership.organization_id

    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    category = request.args.get('category', '')
    export = request.args.get('export', '')

    sd = datetime.strptime(start_date, '%Y-%m-%d').date() if start_date else None
    ed = datetime.strptime(end_date, '%Y-%m-%d').date() if end_date else None
    cat = ExpenseCategoryEnum(category) if category else None

    expenses_data = get_expense_report(org_id, sd, ed, cat)

    if export == 'csv':
        csv_data = export_expenses_csv(expenses_data)
        return Response(
            csv_data,
            mimetype='text/csv',
            headers={'Content-Disposition': 'attachment; filename=expenses_report.csv'}
        )

    return render_template('reports/expenses.html',
        expenses=expenses_data, categories=ExpenseCategoryEnum,
        start_date=start_date, end_date=end_date, selected_category=category,
    )


@reports_bp.route('/profit-loss')
@login_required
@org_required
@role_required(*MANAGER_ROLES)
def profit_loss():
    """Profit & Loss report."""
    membership = get_current_membership()
    org_id = membership.organization_id

    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')

    sd = datetime.strptime(start_date, '%Y-%m-%d') if start_date else None
    ed = datetime.strptime(end_date, '%Y-%m-%d') if end_date else None

    pnl = calculate_profit_loss(org_id, sd, ed)

    return render_template('reports/profit_loss.html',
        pnl=pnl, start_date=start_date, end_date=end_date)


@reports_bp.route('/tax')
@login_required
@org_required
@role_required(*MANAGER_ROLES)
def tax():
    """Tax summary report."""
    membership = get_current_membership()
    org_id = membership.organization_id

    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')

    sd = datetime.strptime(start_date, '%Y-%m-%d') if start_date else None
    ed = datetime.strptime(end_date, '%Y-%m-%d') if end_date else None

    tax_data = get_tax_report(org_id, sd, ed)
    pnl = calculate_profit_loss(org_id, sd, ed)

    return render_template('reports/tax.html',
        tax_data=tax_data, total_tax=pnl['tax_collected'],
        start_date=start_date, end_date=end_date)
