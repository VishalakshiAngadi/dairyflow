from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.auth.decorators import org_required, role_required, get_current_membership, ADMIN_ROLES
from app.models.user import User, Organization, Membership, RoleEnum
from app.services.audit_service import log_action

settings_bp = Blueprint('settings', __name__, url_prefix='/settings')


@settings_bp.route('/')
@login_required
@org_required
@role_required(*ADMIN_ROLES)
def index():
    """Business settings."""
    membership = get_current_membership()
    org = Organization.query.get(membership.organization_id)
    return render_template('settings/index.html', org=org)


@settings_bp.route('/business', methods=['POST'])
@login_required
@org_required
@role_required(*ADMIN_ROLES)
def update_business():
    """Update business information."""
    membership = get_current_membership()
    org = Organization.query.get(membership.organization_id)

    org.name = request.form.get('name', '').strip() or org.name
    org.phone = request.form.get('phone', '').strip()
    org.email = request.form.get('email', '').strip()
    org.address = request.form.get('address', '').strip()
    org.gstin = request.form.get('gstin', '').strip() or None

    db.session.commit()
    log_action(current_user.id, org.id, 'Updated business settings', 'Organization', org.id)
    flash('Business settings updated.', 'success')
    return redirect(url_for('settings.index'))


@settings_bp.route('/users')
@login_required
@org_required
@role_required(*ADMIN_ROLES)
def users():
    """User management."""
    membership = get_current_membership()
    org_id = membership.organization_id

    memberships = Membership.query.filter_by(
        organization_id=org_id
    ).order_by(Membership.created_at).all()

    return render_template('settings/users.html', memberships=memberships)


@settings_bp.route('/users/invite', methods=['POST'])
@login_required
@org_required
@role_required(*ADMIN_ROLES)
def invite_user():
    """Invite a user by email (they must have a Google account)."""
    membership = get_current_membership()
    org_id = membership.organization_id

    email = request.form.get('email', '').strip().lower()
    role = request.form.get('role', 'sales_staff')

    if not email:
        flash('Email is required.', 'danger')
        return redirect(url_for('settings.users'))

    try:
        role_enum = RoleEnum(role)
    except ValueError:
        role_enum = RoleEnum.SALES_STAFF

    # Prevent assigning OWNER role
    if role_enum == RoleEnum.OWNER:
        flash('Cannot assign Owner role.', 'danger')
        return redirect(url_for('settings.users'))

    # Check if user exists
    user = User.query.filter_by(email=email).first()
    if not user:
        flash(f'No account found for {email}. The user must sign in with Google first.', 'warning')
        return redirect(url_for('settings.users'))

    # Check if already a member
    existing = Membership.query.filter_by(
        user_id=user.id,
        organization_id=org_id
    ).first()
    if existing:
        flash(f'{email} is already a member of this business.', 'warning')
        return redirect(url_for('settings.users'))

    new_membership = Membership(
        user_id=user.id,
        organization_id=org_id,
        role=role_enum,
        is_active=True,
    )
    db.session.add(new_membership)
    db.session.commit()

    log_action(current_user.id, org_id, f'Invited user {email} as {role}', 'Membership', new_membership.id)
    flash(f'{email} added as {role_enum.value.replace("_", " ").title()}.', 'success')
    return redirect(url_for('settings.users'))


@settings_bp.route('/users/<int:membership_id>/role', methods=['POST'])
@login_required
@org_required
@role_required(*ADMIN_ROLES)
def change_role(membership_id):
    """Change a user's role."""
    current_membership = get_current_membership()
    org_id = current_membership.organization_id

    target = Membership.query.filter_by(
        id=membership_id,
        organization_id=org_id
    ).first_or_404()

    # Cannot change owner's role
    if target.role == RoleEnum.OWNER:
        flash('Cannot change the owner\'s role.', 'danger')
        return redirect(url_for('settings.users'))

    new_role = request.form.get('role', 'sales_staff')
    try:
        role_enum = RoleEnum(new_role)
    except ValueError:
        role_enum = RoleEnum.SALES_STAFF

    if role_enum == RoleEnum.OWNER:
        flash('Cannot assign Owner role.', 'danger')
        return redirect(url_for('settings.users'))

    target.role = role_enum
    db.session.commit()
    log_action(current_user.id, org_id, f'Changed user role to {new_role}', 'Membership', membership_id)
    flash(f'Role updated to {role_enum.value.replace("_", " ").title()}.', 'success')
    return redirect(url_for('settings.users'))


@settings_bp.route('/users/<int:membership_id>/toggle', methods=['POST'])
@login_required
@org_required
@role_required(*ADMIN_ROLES)
def toggle_user(membership_id):
    """Activate/deactivate a user."""
    current_membership = get_current_membership()
    org_id = current_membership.organization_id

    target = Membership.query.filter_by(
        id=membership_id,
        organization_id=org_id
    ).first_or_404()

    # Cannot deactivate owner
    if target.role == RoleEnum.OWNER:
        flash('Cannot deactivate the owner.', 'danger')
        return redirect(url_for('settings.users'))

    # Cannot deactivate yourself
    if target.user_id == current_user.id:
        flash('Cannot deactivate your own account.', 'danger')
        return redirect(url_for('settings.users'))

    target.is_active = not target.is_active
    db.session.commit()

    status = 'activated' if target.is_active else 'deactivated'
    log_action(current_user.id, org_id, f'User {status}', 'Membership', membership_id)
    flash(f'User {status}.', 'success')
    return redirect(url_for('settings.users'))
