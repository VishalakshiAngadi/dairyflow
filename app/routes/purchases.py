from decimal import Decimal
from datetime import datetime, timezone
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.auth.decorators import org_required, role_required, get_current_membership, INVENTORY_ROLES, MANAGER_ROLES
from app.models.product import Product
from app.models.purchase import Purchase, PurchaseItem
from app.models.sales import PaymentStatusEnum
from app.models.contacts import Supplier
from app.services.inventory_service import record_purchase_stock
from app.services.audit_service import log_action

purchases_bp = Blueprint('purchases', __name__, url_prefix='/purchases')


def generate_purchase_number(org_id):
    """Generate the next purchase number."""
    last = Purchase.query.filter_by(
        organization_id=org_id
    ).order_by(Purchase.id.desc()).first()
    if last:
        try:
            num = int(last.purchase_number.split('-')[-1])
            return f'PUR-{num + 1:06d}'
        except (ValueError, IndexError):
            pass
    return 'PUR-000001'


@purchases_bp.route('/')
@login_required
@org_required
@role_required(*INVENTORY_ROLES)
def index():
    """List all purchases."""
    membership = get_current_membership()
    org_id = membership.organization_id

    page = request.args.get('page', 1, type=int)
    query = Purchase.query.filter_by(organization_id=org_id)
    purchases = query.order_by(Purchase.purchase_date.desc()).paginate(page=page, per_page=20, error_out=False)

    return render_template('purchases/list.html', purchases=purchases)


@purchases_bp.route('/create', methods=['GET', 'POST'])
@login_required
@org_required
@role_required(*INVENTORY_ROLES)
def create():
    """Create a new purchase."""
    membership = get_current_membership()
    org_id = membership.organization_id

    if request.method == 'POST':
        supplier_id = request.form.get('supplier_id', type=int) or None
        payment_status = request.form.get('payment_status', 'unpaid')
        notes = request.form.get('notes', '').strip()
        amount_paid = Decimal(request.form.get('amount_paid', '0') or '0')

        try:
            ps = PaymentStatusEnum(payment_status)
        except ValueError:
            ps = PaymentStatusEnum.UNPAID

        product_ids = request.form.getlist('product_id[]')
        quantities = request.form.getlist('quantity[]')
        unit_prices = request.form.getlist('unit_price[]')
        tax_rates = request.form.getlist('tax_rate[]')
        batch_numbers = request.form.getlist('batch_number[]')
        mfg_dates = request.form.getlist('manufacturing_date[]')
        exp_dates = request.form.getlist('expiry_date[]')

        if not product_ids or not any(product_ids):
            flash('Please add at least one product.', 'danger')
            products = Product.query.filter_by(organization_id=org_id, is_active=True).all()
            suppliers = Supplier.query.filter_by(organization_id=org_id, is_active=True).all()
            return render_template('purchases/create.html', products=products, suppliers=suppliers,
                                   purchase_number=generate_purchase_number(org_id))

        purchase_number = generate_purchase_number(org_id)

        purchase = Purchase(
            organization_id=org_id,
            purchase_number=purchase_number,
            supplier_id=supplier_id,
            purchase_date=datetime.now(timezone.utc),
            payment_status=ps,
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
            bn = batch_numbers[i] if i < len(batch_numbers) else ''
            mfg = mfg_dates[i] if i < len(mfg_dates) else ''
            exp = exp_dates[i] if i < len(exp_dates) else ''

            if qty <= 0:
                continue

            product = Product.query.filter_by(id=pid, organization_id=org_id).first()
            if not product:
                continue

            line_subtotal = qty * price
            line_tax = line_subtotal * (tax_r / 100)
            line_total = line_subtotal + line_tax

            mfg_date = datetime.strptime(mfg, '%Y-%m-%d').date() if mfg else None
            exp_date = datetime.strptime(exp, '%Y-%m-%d').date() if exp else None

            item = PurchaseItem(
                product_id=pid,
                quantity=qty,
                unit_price=price,
                tax_rate=tax_r,
                tax_amount=line_tax,
                total=line_total,
                batch_number=bn or None,
                manufacturing_date=mfg_date,
                expiry_date=exp_date,
            )
            purchase.items.append(item)
            subtotal += line_subtotal
            total_tax += line_tax

        purchase.subtotal = subtotal
        purchase.tax_amount = total_tax
        purchase.total_amount = subtotal + total_tax

        if ps == PaymentStatusEnum.PAID:
            purchase.amount_paid = purchase.total_amount
        else:
            purchase.amount_paid = amount_paid

        db.session.add(purchase)
        db.session.flush()

        # Update inventory
        for item in purchase.items:
            record_purchase_stock(
                org_id, item.product_id, float(item.quantity),
                purchase.id, item.batch_number,
                item.manufacturing_date, item.expiry_date,
                current_user.id
            )

        # Update supplier outstanding
        if supplier_id and ps != PaymentStatusEnum.PAID:
            supplier = Supplier.query.filter_by(id=supplier_id, organization_id=org_id).first()
            if supplier:
                supplier.outstanding_amount = Decimal(str(supplier.outstanding_amount)) + purchase.total_amount - purchase.amount_paid
                supplier.total_purchases = Decimal(str(supplier.total_purchases)) + purchase.total_amount

        db.session.commit()
        log_action(current_user.id, org_id, 'Created purchase', 'Purchase', purchase.id, purchase_number)
        flash(f'Purchase {purchase_number} recorded successfully.', 'success')
        return redirect(url_for('purchases.view', id=purchase.id))

    products = Product.query.filter_by(organization_id=org_id, is_active=True).order_by(Product.name).all()
    suppliers = Supplier.query.filter_by(organization_id=org_id, is_active=True).order_by(Supplier.name).all()

    return render_template('purchases/create.html',
        products=products,
        suppliers=suppliers,
        purchase_number=generate_purchase_number(org_id),
    )


@purchases_bp.route('/<int:id>')
@login_required
@org_required
@role_required(*INVENTORY_ROLES)
def view(id):
    """View purchase details."""
    membership = get_current_membership()
    purchase = Purchase.query.filter_by(id=id, organization_id=membership.organization_id).first_or_404()
    return render_template('purchases/view.html', purchase=purchase)
