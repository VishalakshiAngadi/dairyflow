import csv
import io
from datetime import datetime, timezone
from sqlalchemy import func
from app.extensions import db
from app.models.sales import Sale, SaleItem
from app.models.purchase import Purchase, PurchaseItem
from app.models.product import Product, Category
from app.models.contacts import Customer, Supplier
from app.models.finance import Expense


def get_sales_report(org_id, start_date=None, end_date=None,
                     product_id=None, category_id=None, customer_id=None):
    """Generate sales report data."""
    query = Sale.query.filter_by(organization_id=org_id)

    if start_date:
        query = query.filter(Sale.sale_date >= start_date)
    if end_date:
        query = query.filter(Sale.sale_date <= end_date)
    if customer_id:
        query = query.filter(Sale.customer_id == customer_id)

    sales = query.order_by(Sale.sale_date.desc()).all()

    if product_id or category_id:
        filtered = []
        for sale in sales:
            for item in sale.items:
                product = Product.query.get(item.product_id)
                if product_id and item.product_id == int(product_id):
                    filtered.append(sale)
                    break
                if category_id and product and product.category_id == int(category_id):
                    filtered.append(sale)
                    break
        sales = filtered

    return sales


def get_purchase_report(org_id, start_date=None, end_date=None, supplier_id=None):
    """Generate purchases report data."""
    query = Purchase.query.filter_by(organization_id=org_id)
    if start_date:
        query = query.filter(Purchase.purchase_date >= start_date)
    if end_date:
        query = query.filter(Purchase.purchase_date <= end_date)
    if supplier_id:
        query = query.filter(Purchase.supplier_id == supplier_id)
    return query.order_by(Purchase.purchase_date.desc()).all()


def get_inventory_report(org_id, category_id=None):
    """Generate inventory report data."""
    query = Product.query.filter_by(organization_id=org_id, is_active=True)
    if category_id:
        query = query.filter_by(category_id=category_id)
    return query.order_by(Product.name).all()


def get_expense_report(org_id, start_date=None, end_date=None, category=None):
    """Generate expense report data."""
    query = Expense.query.filter_by(organization_id=org_id)
    if start_date:
        query = query.filter(Expense.expense_date >= start_date)
    if end_date:
        query = query.filter(Expense.expense_date <= end_date)
    if category:
        query = query.filter(Expense.category == category)
    return query.order_by(Expense.expense_date.desc()).all()


def get_tax_report(org_id, start_date=None, end_date=None):
    """Generate tax report data."""
    query = db.session.query(
        Product.name,
        SaleItem.tax_rate,
        func.sum(SaleItem.quantity).label('qty'),
        func.sum(SaleItem.total - SaleItem.tax_amount).label('taxable_amount'),
        func.sum(SaleItem.tax_amount).label('tax_collected'),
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

    return query.group_by(Product.name, SaleItem.tax_rate).all()


def export_sales_csv(sales):
    """Export sales data to CSV string."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Invoice #', 'Date', 'Customer', 'Subtotal', 'Tax', 'Discount', 'Total', 'Payment', 'Status'])
    for sale in sales:
        writer.writerow([
            sale.invoice_number,
            sale.sale_date.strftime('%d-%m-%Y'),
            sale.customer.name if sale.customer else 'Walk-in',
            f'{sale.subtotal:.2f}',
            f'{sale.tax_amount:.2f}',
            f'{sale.discount_amount:.2f}',
            f'{sale.total_amount:.2f}',
            sale.payment_method.value if sale.payment_method else '',
            sale.payment_status.value if sale.payment_status else '',
        ])
    return output.getvalue()


def export_inventory_csv(products):
    """Export inventory data to CSV string."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Product', 'Category', 'SKU', 'Unit', 'Current Stock', 'Min Stock', 'Purchase Price', 'Selling Price', 'Stock Value', 'Status'])
    for p in products:
        writer.writerow([
            p.name,
            p.category.name if p.category else '',
            p.sku or '',
            p.unit.value,
            f'{p.current_stock:.3f}',
            f'{p.min_stock_level:.3f}',
            f'{p.purchase_price:.2f}',
            f'{p.selling_price:.2f}',
            f'{p.stock_value:.2f}',
            p.stock_status.replace('_', ' ').title(),
        ])
    return output.getvalue()


def export_expenses_csv(expenses):
    """Export expense data to CSV string."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Date', 'Category', 'Description', 'Amount', 'Payment Method'])
    for e in expenses:
        writer.writerow([
            e.expense_date.strftime('%d-%m-%Y') if e.expense_date else '',
            e.category.value.replace('_', ' ').title() if e.category else '',
            e.description or '',
            f'{e.amount:.2f}',
            e.payment_method or '',
        ])
    return output.getvalue()
