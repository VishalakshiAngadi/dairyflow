from decimal import Decimal
from app.extensions import db
from app.models.product import Product
from app.models.inventory import InventoryTransaction, Batch, TransactionTypeEnum


def record_stock_change(org_id, product_id, transaction_type, quantity,
                        reference_type=None, reference_id=None,
                        batch_number=None, manufacturing_date=None,
                        expiry_date=None, notes=None, user_id=None):
    """
    Record a stock movement and update product's current_stock.
    quantity should be positive for stock IN, negative for stock OUT.
    """
    product = Product.query.filter_by(
        id=product_id,
        organization_id=org_id
    ).first()

    if not product:
        raise ValueError(f'Product {product_id} not found in organization {org_id}')

    previous_stock = product.current_stock
    new_stock = Decimal(str(previous_stock)) + Decimal(str(quantity))

    # Prevent negative stock
    if new_stock < 0:
        raise ValueError(f'Insufficient stock. Current: {previous_stock}, Requested: {abs(quantity)}')

    # Update product stock
    product.current_stock = new_stock

    # Record transaction
    transaction = InventoryTransaction(
        organization_id=org_id,
        product_id=product_id,
        transaction_type=transaction_type,
        quantity=Decimal(str(quantity)),
        previous_stock=previous_stock,
        new_stock=new_stock,
        reference_type=reference_type,
        reference_id=reference_id,
        batch_number=batch_number,
        notes=notes,
        created_by=user_id,
    )
    db.session.add(transaction)

    # Create/update batch if batch info provided
    if batch_number and transaction_type == TransactionTypeEnum.PURCHASE:
        batch = Batch.query.filter_by(
            organization_id=org_id,
            batch_number=batch_number
        ).first()
        if batch:
            batch.remaining_quantity = Decimal(str(batch.remaining_quantity)) + Decimal(str(quantity))
            batch.quantity = Decimal(str(batch.quantity)) + Decimal(str(quantity))
        else:
            batch = Batch(
                organization_id=org_id,
                product_id=product_id,
                batch_number=batch_number,
                quantity=Decimal(str(abs(quantity))),
                remaining_quantity=Decimal(str(abs(quantity))),
                manufacturing_date=manufacturing_date,
                expiry_date=expiry_date,
            )
            db.session.add(batch)

    return transaction


def record_purchase_stock(org_id, product_id, quantity, purchase_id=None,
                          batch_number=None, manufacturing_date=None,
                          expiry_date=None, user_id=None):
    """Record stock increase from a purchase."""
    return record_stock_change(
        org_id=org_id,
        product_id=product_id,
        transaction_type=TransactionTypeEnum.PURCHASE,
        quantity=abs(Decimal(str(quantity))),  # Always positive for purchase
        reference_type='purchase',
        reference_id=purchase_id,
        batch_number=batch_number,
        manufacturing_date=manufacturing_date,
        expiry_date=expiry_date,
        user_id=user_id,
    )


def record_sale_stock(org_id, product_id, quantity, sale_id=None, user_id=None):
    """Record stock decrease from a sale."""
    return record_stock_change(
        org_id=org_id,
        product_id=product_id,
        transaction_type=TransactionTypeEnum.SALE,
        quantity=-abs(Decimal(str(quantity))),  # Always negative for sale
        reference_type='sale',
        reference_id=sale_id,
        user_id=user_id,
    )


def adjust_stock(org_id, product_id, quantity, transaction_type, notes=None, user_id=None):
    """Record a manual stock adjustment (damaged, expired, return, adjustment)."""
    return record_stock_change(
        org_id=org_id,
        product_id=product_id,
        transaction_type=transaction_type,
        quantity=Decimal(str(quantity)),
        notes=notes,
        user_id=user_id,
    )
