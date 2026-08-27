from decimal import Decimal
from datetime import datetime, timedelta, timezone, date
from sqlalchemy import func, extract
from app.extensions import db
from app.models.sales import Sale, SaleItem
from app.models.purchase import Purchase, PurchaseItem
from app.models.finance import Expense
from app.models.product import Product


def get_revenue(org_id, start_date=None, end_date=None):
    """Total sales revenue for the period."""
    query = db.session.query(
        func.coalesce(func.sum(Sale.total_amount), 0)
    ).filter(Sale.organization_id == org_id)

    if start_date:
        query = query.filter(Sale.sale_date >= start_date)
    if end_date:
        query = query.filter(Sale.sale_date <= end_date)

    return float(query.scalar() or 0)


def get_cogs(org_id, start_date=None, end_date=None):
    """Cost of Goods Sold: sum of (purchase_price * quantity) for items sold."""
    query = db.session.query(
        func.coalesce(func.sum(SaleItem.quantity * Product.purchase_price), 0)
    ).join(
        Product, SaleItem.product_id == Product.id
    ).join(
        Sale, SaleItem.sale_id == Sale.id
    ).filter(Sale.organization_id == org_id)

    if start_date:
        query = query.filter(Sale.sale_date >= start_date)
    if end_date:
        query = query.filter(Sale.sale_date <= end_date)

    return float(query.scalar() or 0)


def get_operating_expenses(org_id, start_date=None, end_date=None):
    """Total operating expenses for the period."""
    query = db.session.query(
        func.coalesce(func.sum(Expense.amount), 0)
    ).filter(Expense.organization_id == org_id)

    if start_date:
        query = query.filter(Expense.expense_date >= start_date)
    if end_date:
        query = query.filter(Expense.expense_date <= end_date)

    return float(query.scalar() or 0)


def get_tax_collected(org_id, start_date=None, end_date=None):
    """Total tax collected from sales."""
    query = db.session.query(
        func.coalesce(func.sum(Sale.tax_amount), 0)
    ).filter(Sale.organization_id == org_id)

    if start_date:
        query = query.filter(Sale.sale_date >= start_date)
    if end_date:
        query = query.filter(Sale.sale_date <= end_date)

    return float(query.scalar() or 0)


def calculate_profit_loss(org_id, start_date=None, end_date=None):
    """
    Calculate P&L:
    Revenue - COGS - Operating Expenses = Net Profit
    """
    revenue = get_revenue(org_id, start_date, end_date)
    cogs = get_cogs(org_id, start_date, end_date)
    expenses = get_operating_expenses(org_id, start_date, end_date)
    tax_collected = get_tax_collected(org_id, start_date, end_date)

    gross_profit = revenue - cogs
    net_profit = gross_profit - expenses

    return {
        'revenue': revenue,
        'cogs': cogs,
        'gross_profit': gross_profit,
        'operating_expenses': expenses,
        'net_profit': net_profit,
        'tax_collected': tax_collected,
    }


def get_monthly_data(org_id, year=None):
    """Get monthly sales and profit data for charts."""
    if year is None:
        year = datetime.now(timezone.utc).year

    monthly_sales = []
    monthly_profits = []
    labels = []

    for month in range(1, 13):
        start = datetime(year, month, 1, tzinfo=timezone.utc)
        if month == 12:
            end = datetime(year + 1, 1, 1, tzinfo=timezone.utc)
        else:
            end = datetime(year, month + 1, 1, tzinfo=timezone.utc)

        revenue = get_revenue(org_id, start, end)
        pnl = calculate_profit_loss(org_id, start, end)

        monthly_sales.append(revenue)
        monthly_profits.append(pnl['net_profit'])
        labels.append(start.strftime('%b'))

    return {
        'labels': labels,
        'sales': monthly_sales,
        'profits': monthly_profits,
    }


def get_product_wise_sales(org_id, start_date=None, end_date=None, limit=10):
    """Get top products by sales amount."""
    query = db.session.query(
        Product.name,
        func.coalesce(func.sum(SaleItem.total), 0).label('total_sales')
    ).join(
        SaleItem, Product.id == SaleItem.product_id
    ).join(
        Sale, SaleItem.sale_id == Sale.id
    ).filter(
        Sale.organization_id == org_id
    )

    if start_date:
        query = query.filter(Sale.sale_date >= start_date)
    if end_date:
        query = query.filter(Sale.sale_date <= end_date)

    results = query.group_by(Product.name).order_by(
        func.sum(SaleItem.total).desc()
    ).limit(limit).all()

    return {
        'labels': [r[0] for r in results],
        'data': [float(r[1]) for r in results],
    }


def get_expense_breakdown(org_id, start_date=None, end_date=None):
    """Get expenses grouped by category."""
    query = db.session.query(
        Expense.category,
        func.coalesce(func.sum(Expense.amount), 0).label('total')
    ).filter(Expense.organization_id == org_id)

    if start_date:
        query = query.filter(Expense.expense_date >= start_date)
    if end_date:
        query = query.filter(Expense.expense_date <= end_date)

    results = query.group_by(Expense.category).all()

    return {
        'labels': [r[0].value.replace('_', ' ').title() for r in results],
        'data': [float(r[1]) for r in results],
    }
