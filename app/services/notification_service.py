from datetime import datetime, timedelta, timezone
from app.extensions import db
from app.models.product import Product
from app.models.inventory import Batch
from app.models.contacts import Customer, Supplier
from app.models.system import Notification, NotificationTypeEnum


def generate_notifications(org_id):
    """Generate notifications for low stock, expiring batches, outstanding payments."""

    # Low stock alerts
    low_stock_products = Product.query.filter(
        Product.organization_id == org_id,
        Product.is_active == True,
        Product.current_stock <= Product.min_stock_level,
        Product.min_stock_level > 0
    ).all()

    for product in low_stock_products:
        # Check if notification already exists (unread)
        existing = Notification.query.filter_by(
            organization_id=org_id,
            notification_type=NotificationTypeEnum.LOW_STOCK,
            entity_type='product',
            entity_id=product.id,
            is_read=False
        ).first()
        if not existing:
            if float(product.current_stock) <= 0:
                title = f'{product.name} is out of stock!'
                message = f'{product.name} stock is 0. Please reorder immediately.'
            else:
                title = f'{product.name} stock is below minimum level'
                message = f'{product.name} stock ({product.current_stock} {product.unit.value}) is below minimum level ({product.min_stock_level} {product.unit.value}).'
            notification = Notification(
                organization_id=org_id,
                title=title,
                message=message,
                notification_type=NotificationTypeEnum.LOW_STOCK,
                entity_type='product',
                entity_id=product.id,
            )
            db.session.add(notification)

    # Expiring batch alerts (within 3 days)
    threshold_date = datetime.now(timezone.utc).date() + timedelta(days=3)
    expiring_batches = Batch.query.filter(
        Batch.organization_id == org_id,
        Batch.is_active == True,
        Batch.remaining_quantity > 0,
        Batch.expiry_date != None,
        Batch.expiry_date <= threshold_date
    ).all()

    for batch in expiring_batches:
        existing = Notification.query.filter_by(
            organization_id=org_id,
            notification_type=NotificationTypeEnum.EXPIRING_BATCH,
            entity_type='batch',
            entity_id=batch.id,
            is_read=False
        ).first()
        if not existing:
            days = batch.days_until_expiry
            if days is not None and days < 0:
                title = f'Batch {batch.batch_number} has expired!'
                message = f'{batch.product.name} batch {batch.batch_number} expired {abs(days)} day(s) ago.'
            else:
                title = f'Batch {batch.batch_number} expires in {days} day(s)'
                message = f'{batch.product.name} batch {batch.batch_number} expires on {batch.expiry_date.strftime("%d-%m-%Y")}.'
            notification = Notification(
                organization_id=org_id,
                title=title,
                message=message,
                notification_type=NotificationTypeEnum.EXPIRING_BATCH,
                entity_type='batch',
                entity_id=batch.id,
            )
            db.session.add(notification)

    # Outstanding customer payments
    outstanding_customers = Customer.query.filter(
        Customer.organization_id == org_id,
        Customer.outstanding_balance > 1000  # Only significant amounts
    ).all()

    for customer in outstanding_customers:
        existing = Notification.query.filter_by(
            organization_id=org_id,
            notification_type=NotificationTypeEnum.OUTSTANDING_CUSTOMER,
            entity_type='customer',
            entity_id=customer.id,
            is_read=False
        ).first()
        if not existing:
            notification = Notification(
                organization_id=org_id,
                title=f'Outstanding payment from {customer.name}',
                message=f'{customer.name} has an outstanding balance of ₹{customer.outstanding_balance:,.2f}.',
                notification_type=NotificationTypeEnum.OUTSTANDING_CUSTOMER,
                entity_type='customer',
                entity_id=customer.id,
            )
            db.session.add(notification)

    # Outstanding supplier payments
    outstanding_suppliers = Supplier.query.filter(
        Supplier.organization_id == org_id,
        Supplier.outstanding_amount > 1000
    ).all()

    for supplier in outstanding_suppliers:
        existing = Notification.query.filter_by(
            organization_id=org_id,
            notification_type=NotificationTypeEnum.OUTSTANDING_SUPPLIER,
            entity_type='supplier',
            entity_id=supplier.id,
            is_read=False
        ).first()
        if not existing:
            notification = Notification(
                organization_id=org_id,
                title=f'Outstanding payment to {supplier.name}',
                message=f'You owe {supplier.name} ₹{supplier.outstanding_amount:,.2f}.',
                notification_type=NotificationTypeEnum.OUTSTANDING_SUPPLIER,
                entity_type='supplier',
                entity_id=supplier.id,
            )
            db.session.add(notification)

    db.session.commit()
