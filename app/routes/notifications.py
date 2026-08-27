from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from app.extensions import db
from app.auth.decorators import org_required, role_required, get_current_membership, ALL_ROLES
from app.models.system import Notification

notifications_bp = Blueprint('notifications', __name__, url_prefix='/notifications')


@notifications_bp.route('/')
@login_required
@org_required
@role_required(*ALL_ROLES)
def index():
    """List all notifications."""
    membership = get_current_membership()
    org_id = membership.organization_id
    page = request.args.get('page', 1, type=int)

    notifications = Notification.query.filter_by(
        organization_id=org_id
    ).order_by(
        Notification.is_read.asc(),
        Notification.created_at.desc()
    ).paginate(page=page, per_page=20, error_out=False)

    return render_template('notifications/list.html', notifications=notifications)


@notifications_bp.route('/<int:id>/read', methods=['POST'])
@login_required
@org_required
@role_required(*ALL_ROLES)
def mark_read(id):
    """Mark a notification as read."""
    membership = get_current_membership()
    notification = Notification.query.filter_by(
        id=id,
        organization_id=membership.organization_id
    ).first_or_404()
    notification.is_read = True
    db.session.commit()
    return redirect(url_for('notifications.index'))


@notifications_bp.route('/mark-all-read', methods=['POST'])
@login_required
@org_required
@role_required(*ALL_ROLES)
def mark_all_read():
    """Mark all notifications as read."""
    membership = get_current_membership()
    Notification.query.filter_by(
        organization_id=membership.organization_id,
        is_read=False
    ).update({'is_read': True})
    db.session.commit()
    flash('All notifications marked as read.', 'success')
    return redirect(url_for('notifications.index'))
