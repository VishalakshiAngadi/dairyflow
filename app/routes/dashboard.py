from datetime import datetime, timedelta, timezone, date
from flask import Blueprint, render_template, jsonify, request
from flask_login import login_required, current_user
from sqlalchemy import func
from app.extensions import db
from app.auth.decorators import org_required, get_current_membership, ALL_ROLES, role_required
from app.models.product import Product
from app.models.sales import Sale, SaleItem
from app.models.purchase import Purchase
from app.models.finance import Expense
from app.models.contacts import Customer, Supplier
from app.services.financial_service import (
    calculate_profit_loss, get_monthly_data,
    get_product_wise_sales, get_expense_breakdown
)
from app.services.notification_service import generate_notifications

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')


@dashboard_bp.route('/')
@login_required
@org_required
@role_required(*ALL_ROLES)
def index():
    """Main dashboard with KPI cards."""
    membership = get_current_membership()
    org_id = membership.organization_id

    # Generate notifications on dashboard load
    generate_notifications(org_id)

    today = datetime.now(timezone.utc).date()
    month_start = today.replace(day=1)

    # Today's stats
    today_start = datetime.combine(today, datetime.min.time()).replace(tzinfo=timezone.utc)
    today_end = today_start + timedelta(days=1)

    today_sales = db.session.query(
        func.coalesce(func.sum(Sale.total_amount), 0)
    ).filter(
        Sale.organization_id == org_id,
        Sale.sale_date >= today_start,
        Sale.sale_date < today_end
    ).scalar()

    today_expenses = db.session.query(
        func.coalesce(func.sum(Expense.amount), 0)
    ).filter(
        Expense.organization_id == org_id,
        Expense.expense_date == today
    ).scalar()

    # Monthly stats
    month_start_dt = datetime.combine(month_start, datetime.min.time()).replace(tzinfo=timezone.utc)

    monthly_pnl = calculate_profit_loss(org_id, month_start_dt, today_end)

    # Inventory stats
    total_inventory_value = db.session.query(
        func.coalesce(func.sum(Product.current_stock * Product.purchase_price), 0)
    ).filter(
        Product.organization_id == org_id,
        Product.is_active == True
    ).scalar()

    low_stock_count = Product.query.filter(
        Product.organization_id == org_id,
        Product.is_active == True,
        Product.current_stock <= Product.min_stock_level,
        Product.min_stock_level > 0
    ).count()

    # Outstanding payments
    outstanding_customer = db.session.query(
        func.coalesce(func.sum(Customer.outstanding_balance), 0)
    ).filter(Customer.organization_id == org_id).scalar()

    outstanding_supplier = db.session.query(
        func.coalesce(func.sum(Supplier.outstanding_amount), 0)
    ).filter(Supplier.organization_id == org_id).scalar()

    # Today's P&L
    today_pnl = calculate_profit_loss(org_id, today_start, today_end)

    return render_template('dashboard/index.html',
        today_sales=float(today_sales),
        today_expenses=float(today_expenses),
        today_profit=today_pnl['net_profit'],
        monthly_sales=monthly_pnl['revenue'],
        monthly_profit=monthly_pnl['net_profit'],
        total_inventory_value=float(total_inventory_value),
        low_stock_count=low_stock_count,
        outstanding_customer=float(outstanding_customer),
        outstanding_supplier=float(outstanding_supplier),
    )


@dashboard_bp.route('/api/charts')
@login_required
@org_required
def charts_data():
    """JSON endpoint for Chart.js dashboard charts."""
    membership = get_current_membership()
    org_id = membership.organization_id

    today = datetime.now(timezone.utc)
    year = int(request.args.get('year', today.year))

    # Monthly sales & profit
    monthly = get_monthly_data(org_id, year)

    # Product-wise sales (current month)
    month_start = today.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    product_sales = get_product_wise_sales(org_id, month_start, today)

    # Expense breakdown (current month)
    expense_data = get_expense_breakdown(org_id, month_start.date(), today.date())

    # Inventory status
    products = Product.query.filter_by(
        organization_id=org_id,
        is_active=True
    ).all()

    healthy = sum(1 for p in products if p.stock_status == 'healthy')
    low = sum(1 for p in products if p.stock_status == 'low_stock')
    out = sum(1 for p in products if p.stock_status == 'out_of_stock')

    return jsonify({
        'monthly': monthly,
        'product_sales': product_sales,
        'expense_breakdown': expense_data,
        'inventory_status': {
            'labels': ['Healthy', 'Low Stock', 'Out of Stock'],
            'data': [healthy, low, out],
        }
    })
