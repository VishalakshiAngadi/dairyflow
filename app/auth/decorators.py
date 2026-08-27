from functools import wraps
from flask import abort, flash, redirect, url_for
from flask_login import current_user
from app.models.user import Membership, RoleEnum


def get_current_membership():
    """Get the current user's active membership from the database.
    Never trust client-supplied org_id or role."""
    if not current_user.is_authenticated:
        return None
    return Membership.query.filter_by(
        user_id=current_user.id,
        is_active=True
    ).first()


def get_org_id():
    """Get the current user's organization ID from server-side session."""
    membership = get_current_membership()
    return membership.organization_id if membership else None


def org_required(f):
    """Decorator: user must belong to an organization."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('auth.login_page'))
        membership = get_current_membership()
        if not membership:
            flash('Please complete your business setup first.', 'warning')
            return redirect(url_for('auth.onboarding'))
        return f(*args, **kwargs)
    return decorated_function


def role_required(*roles):
    """Decorator: user must have one of the specified roles.
    Usage: @role_required(RoleEnum.OWNER, RoleEnum.ADMIN)
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('auth.login_page'))
            membership = get_current_membership()
            if not membership:
                flash('Please complete your business setup first.', 'warning')
                return redirect(url_for('auth.onboarding'))
            if membership.role not in roles:
                abort(403)
            return f(*args, **kwargs)
        return decorated_function
    return decorator


# Convenience permission groups
ADMIN_ROLES = (RoleEnum.OWNER, RoleEnum.ADMIN)
MANAGER_ROLES = (RoleEnum.OWNER, RoleEnum.ADMIN, RoleEnum.MANAGER)
SALES_ROLES = (RoleEnum.OWNER, RoleEnum.ADMIN, RoleEnum.MANAGER, RoleEnum.SALES_STAFF)
INVENTORY_ROLES = (RoleEnum.OWNER, RoleEnum.ADMIN, RoleEnum.MANAGER, RoleEnum.INVENTORY_STAFF)
ALL_ROLES = (RoleEnum.OWNER, RoleEnum.ADMIN, RoleEnum.MANAGER, RoleEnum.SALES_STAFF, RoleEnum.INVENTORY_STAFF)
