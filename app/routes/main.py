from flask import Blueprint, render_template
from flask_login import current_user

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def landing():
    """Public landing page."""
    if current_user.is_authenticated:
        from app.models.user import Membership
        membership = Membership.query.filter_by(
            user_id=current_user.id,
            is_active=True
        ).first()
        if membership:
            from flask import redirect, url_for
            return redirect(url_for('dashboard.index'))
    return render_template('landing.html')
