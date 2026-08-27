from datetime import datetime, timezone
from flask import Blueprint, redirect, url_for, flash, render_template, request, session, current_app
from flask_login import login_user, logout_user, login_required, current_user
from app.extensions import db, oauth
from app.models.user import User, Organization, Membership, RoleEnum, BusinessTypeEnum
from app.models.product import Category, DEFAULT_CATEGORIES
from app.services.audit_service import log_action

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')


@auth_bp.route('/login')
def login_page():
    """Show login page or redirect if already authenticated."""
    if current_user.is_authenticated:
        membership = Membership.query.filter_by(
            user_id=current_user.id,
            is_active=True
        ).first()
        if membership:
            return redirect(url_for('dashboard.index'))
        return redirect(url_for('auth.onboarding'))
    return render_template('auth/login.html')


@auth_bp.route('/google')
def google_login():
    """Initiate Google OAuth flow."""
    redirect_uri = current_app.config['OAUTH_REDIRECT_URI']
    return oauth.google.authorize_redirect(redirect_uri)


@auth_bp.route('/google/callback')
def google_callback():
    """Handle Google OAuth callback."""
    try:
        token = oauth.google.authorize_access_token()
        user_info = token.get('userinfo')
        if not user_info:
            user_info = oauth.google.userinfo()

        google_id = user_info.get('sub')
        email = user_info.get('email')
        name = user_info.get('name', email)
        avatar_url = user_info.get('picture')

        if not google_id or not email:
            flash('Could not retrieve your Google account information.', 'danger')
            return redirect(url_for('auth.login_page'))

        # Find or create user
        user = User.query.filter_by(google_id=google_id).first()

        if not user:
            user = User(
                google_id=google_id,
                email=email,
                name=name,
                avatar_url=avatar_url,
            )
            db.session.add(user)
            db.session.commit()

        # Update last login
        user.last_login = datetime.now(timezone.utc)
        user.name = name
        user.avatar_url = avatar_url
        db.session.commit()

        # Login user
        login_user(user, remember=True)

        # Check if user has an organization
        membership = Membership.query.filter_by(
            user_id=user.id,
            is_active=True
        ).first()

        if membership:
            flash(f'Welcome back, {user.name}!', 'success')
            return redirect(url_for('dashboard.index'))
        else:
            return redirect(url_for('auth.onboarding'))

    except Exception as e:
        current_app.logger.error(f'OAuth callback error: {str(e)}')
        flash('Authentication failed. Please try again.', 'danger')
        return redirect(url_for('auth.login_page'))


@auth_bp.route('/onboarding', methods=['GET', 'POST'])
@login_required
def onboarding():
    """New user business creation."""
    # Check if user already has a business
    existing = Membership.query.filter_by(
        user_id=current_user.id,
        is_active=True
    ).first()
    if existing:
        return redirect(url_for('dashboard.index'))

    if request.method == 'POST':
        business_name = request.form.get('business_name', '').strip()
        business_type = request.form.get('business_type', 'dairy_farm')
        phone = request.form.get('phone', '').strip()
        address = request.form.get('address', '').strip()
        gstin = request.form.get('gstin', '').strip()

        if not business_name:
            flash('Business name is required.', 'danger')
            return render_template('auth/onboarding.html')

        # Validate business type
        try:
            btype = BusinessTypeEnum(business_type)
        except ValueError:
            btype = BusinessTypeEnum.DAIRY_FARM

        # Create organization
        org = Organization(
            name=business_name,
            business_type=btype,
            phone=phone,
            address=address,
            email=current_user.email,
            gstin=gstin or None,
            owner_id=current_user.id,
        )
        db.session.add(org)
        db.session.flush()  # Get org.id

        # Create owner membership
        membership = Membership(
            user_id=current_user.id,
            organization_id=org.id,
            role=RoleEnum.OWNER,
            is_active=True,
        )
        db.session.add(membership)

        # Create default categories
        for cat_name in DEFAULT_CATEGORIES:
            category = Category(
                organization_id=org.id,
                name=cat_name,
                is_default=True,
            )
            db.session.add(category)

        db.session.commit()

        log_action(current_user.id, org.id, 'Created business', 'Organization', org.id)

        flash(f'Welcome to DairyFlow! "{business_name}" has been set up.', 'success')
        return redirect(url_for('dashboard.index'))

    return render_template('auth/onboarding.html')


@auth_bp.route('/logout')
@login_required
def logout():
    """Log out the current user."""
    logout_user()
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('main.landing'))
