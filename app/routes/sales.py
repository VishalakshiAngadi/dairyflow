from decimal import Decimal
from datetime import datetime, timezone
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app.extensions import db
from app.auth.decorators import org_required, role_required, get_current_membership, SALES_ROLES
from app.models.product import Product
from app.models.sales import Sale, SaleItem, PaymentMethodEnum, PaymentStatusEnum
from app.models.contacts import Customer
from app.services.inventory_service import record_sale_stock
from app.services.audit_service import log_action

sales_bp = Blueprint('sales', __name__, url_prefix='/sales')


def generate_invoice_number(org_id):
    """Generate the next invoice number for this organization."""
    last_sale = Sale.query.filter_by(
        organization_id=org_id
    ).order_by(Sale.id.desc()).first()

    if last_sale:
        try:
            last_num = int(last_sale.invoice_number.split('-')[-1])
            return f'INV-{last_num + 1:06d}'
        except (ValueError, IndexError):
            pass

    return 'INV-000001'


@sales_bp.route('/')
@login_required
@org_required
@role_required(*SALES_ROLES)
def index():
    """List all sales."""
    membership = get_current_membership()
    org_id = membership.organization_id

    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()
    payment_status = request.args.get('payment_status', '')

    query = Sale.query.filter_by(organization_id=org_id)

    if search:
        query = query.filter(Sale.invoice_number.ilike(f'%{search}%'))
    if payment_status:
        try:
            query = query.filter(Sale.payment_status == PaymentStatusEnum(payment_status))
        except ValueError:
            pass

    sales = query.order_by(Sale.sale_date.desc()).paginate(page=page, per_page=20, error_out=False)

    return render_template('sales/list.html', sales=sales, search=search, selected_status=payment_status)


@sales_bp.route('/create', methods=['GET', 'POST'])
@login_required
@org_required
@role_required(*SALES_ROLES)
def create():
    """Create a new sale."""
    membership = get_current_membership()
    org_id = membership.organization_id

    if request.method == 'POST':
        customer_id = request.form.get('customer_id', type=int) or None
        payment_method = request.form.get('payment_method', 'cash')
        payment_status = request.form.get('payment_status', 'paid')
        discount_amount = Decimal(request.form.get('discount_amount', '0') or '0')
        notes = request.form.get('notes', '').strip()
        amount_paid = Decimal(request.form.get('amount_paid', '0') or '0')

        try:
            pm = PaymentMethodEnum(payment_method)
        except ValueError:
            pm = PaymentMethodEnum.CASH

        try:
            ps = PaymentStatusEnum(payment_status)
        except ValueError:
            ps = PaymentStatusEnum.PAID

        # Parse items
        product_ids = request.form.getlist('product_id[]')
        quantities = request.form.getlist('quantity[]')
        unit_prices = request.form.getlist('unit_price[]')
        tax_rates = request.form.getlist('tax_rate[]')
        discounts = request.form.getlist('item_discount[]')

        if not product_ids or not any(product_ids):
            flash('Please add at least one product to the sale.', 'danger')
            products = Product.query.filter_by(organization_id=org_id, is_active=True).all()
            customers = Customer.query.filter_by(organization_id=org_id, is_active=True).all()
            return render_template('sales/create.html', products=products, customers=customers,
                                   invoice_number=generate_invoice_number(org_id))

        invoice_number = generate_invoice_number(org_id)

        sale = Sale(
            organization_id=org_id,
            invoice_number=invoice_number,
            customer_id=customer_id,
            sale_date=datetime.now(timezone.utc),
            payment_method=pm,
            payment_status=ps,
            discount_amount=discount_amount,
            notes=notes,
            created_by=current_user.id,
        )

        subtotal = Decimal('0')
        total_tax = Decimal('0')

        for i in range(len(product_ids)):
            if not product_ids[i]:
                continue

            pid = int(product_ids[i])
            qty = Decimal(quantities[i] or '0')
            price = Decimal(unit_prices[i] or '0')
            tax_r = Decimal(tax_rates[i] if i < len(tax_rates) else '0')
            disc = Decimal(discounts[i] if i < len(discounts) else '0')

            if qty <= 0:
                continue

            # Verify product belongs to org
            product = Product.query.filter_by(id=pid, organization_id=org_id).first()
            if not product:
                continue

            line_subtotal = qty * price
            line_tax = (line_subtotal - disc) * (tax_r / 100)
            line_total = line_subtotal + line_tax - disc

            item = SaleItem(
                product_id=pid,
                quantity=qty,
                unit_price=price,
                tax_rate=tax_r,
                tax_amount=line_tax,
                discount=disc,
                total=line_total,
            )
            sale.items.append(item)

            subtotal += line_subtotal
            total_tax += line_tax

        sale.subtotal = subtotal
        sale.tax_amount = total_tax
        sale.total_amount = subtotal + total_tax - discount_amount

        if ps == PaymentStatusEnum.PAID:
            sale.amount_paid = sale.total_amount
        else:
            sale.amount_paid = amount_paid

        db.session.add(sale)
        db.session.flush()

        # Update inventory for each item
        errors = []
        for item in sale.items:
            try:
                record_sale_stock(org_id, item.product_id, float(item.quantity), sale.id, current_user.id)
            except ValueError as e:
                errors.append(str(e))

        if errors:
            db.session.rollback()
            for err in errors:
                flash(err, 'danger')
            products = Product.query.filter_by(organization_id=org_id, is_active=True).all()
            customers = Customer.query.filter_by(organization_id=org_id, is_active=True).all()
            return render_template('sales/create.html', products=products, customers=customers,
                                   invoice_number=generate_invoice_number(org_id))

        # Update customer outstanding balance
        if customer_id and ps != PaymentStatusEnum.PAID:
            customer = Customer.query.filter_by(id=customer_id, organization_id=org_id).first()
            if customer:
                customer.outstanding_balance = Decimal(str(customer.outstanding_balance)) + sale.total_amount - sale.amount_paid
                customer.total_purchases = Decimal(str(customer.total_purchases)) + sale.total_amount

        db.session.commit()

        log_action(current_user.id, org_id, 'Created sale', 'Sale', sale.id, invoice_number)
        flash(f'Sale {invoice_number} created successfully.', 'success')
        return redirect(url_for('sales.view', id=sale.id))

    products = Product.query.filter_by(organization_id=org_id, is_active=True).order_by(Product.name).all()
    customers = Customer.query.filter_by(organization_id=org_id, is_active=True).order_by(Customer.name).all()

    return render_template('sales/create.html',
        products=products,
        customers=customers,
        invoice_number=generate_invoice_number(org_id),
    )


@sales_bp.route('/<int:id>')
@login_required
@org_required
@role_required(*SALES_ROLES)
def view(id):
    """View sale details."""
    membership = get_current_membership()
    sale = Sale.query.filter_by(id=id, organization_id=membership.organization_id).first_or_404()
    return render_template('sales/view.html', sale=sale)


@sales_bp.route('/api/product/<int:product_id>')
@login_required
@org_required
def get_product_info(product_id):
    """API: Get product info for the sales form."""
    membership = get_current_membership()
    product = Product.query.filter_by(
        id=product_id,
        organization_id=membership.organization_id,
        is_active=True
    ).first()
    if not product:
        return jsonify({'error': 'Product not found'}), 404
    return jsonify({
        'id': product.id,
        'name': product.name,
        'selling_price': float(product.selling_price),
        'purchase_price': float(product.purchase_price),
        'tax_rate': float(product.tax_rate),
        'current_stock': float(product.current_stock),
        'unit': product.unit.value,
    })
