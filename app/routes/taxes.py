from datetime import datetime
from flask import Blueprint, render_template, request
from flask_login import login_required
from sqlalchemy import func
from app.extensions import db
from app.auth.decorators import org_required, role_required, get_current_membership, MANAGER_ROLES
from app.models.sales import Sale, SaleItem
from app.models.product import Product
from app.services.financial_service import get_tax_collected

taxes_bp = Blueprint('taxes', __name__, url_prefix='/taxes')


@taxes_bp.route('/')
@login_required
@org_required
@role_required(*MANAGER_ROLES)
def index():
    """Tax overview and summary."""
    membership = get_current_membership()
    org_id = membership.organization_id

    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')

    sd = datetime.strptime(start_date, '%Y-%m-%d') if start_date else None
    ed = datetime.strptime(end_date, '%Y-%m-%d') if end_date else None

    # Tax by product
    query = db.session.query(
        Product.name,
        SaleItem.tax_rate,
        func.sum(SaleItem.quantity).label('qty'),
        func.sum(SaleItem.total - SaleItem.tax_amount).label('taxable'),
        func.sum(SaleItem.tax_amount).label('tax'),
    ).join(
        SaleItem, Product.id == SaleItem.product_id
    ).join(
        Sale, SaleItem.sale_id == Sale.id
    ).filter(Sale.organization_id == org_id)

    if sd:
        query = query.filter(Sale.sale_date >= sd)
    if ed:
        query = query.filter(Sale.sale_date <= ed)

    by_product = query.group_by(Product.name, SaleItem.tax_rate).all()

    # Tax by rate
    rate_query = db.session.query(
        SaleItem.tax_rate,
        func.sum(SaleItem.total - SaleItem.tax_amount).label('taxable'),
        func.sum(SaleItem.tax_amount).label('tax'),
    ).join(
        Sale, SaleItem.sale_id == Sale.id
    ).filter(Sale.organization_id == org_id)

    if sd:
        rate_query = rate_query.filter(Sale.sale_date >= sd)
    if ed:
        rate_query = rate_query.filter(Sale.sale_date <= ed)

    by_rate = rate_query.group_by(SaleItem.tax_rate).all()

    total_tax = sum(float(r.tax or 0) for r in by_rate)
    total_taxable = sum(float(r.taxable or 0) for r in by_rate)

    return render_template('taxes/index.html',
        by_product=by_product,
        by_rate=by_rate,
        total_tax=total_tax,
        total_taxable=total_taxable,
        start_date=start_date,
        end_date=end_date,
    )
