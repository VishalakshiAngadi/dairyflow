import os
from flask import Flask, render_template, g
from flask_login import current_user
from dotenv import load_dotenv

from config import config_map

load_dotenv()


def create_app(config_name=None):
    """Application factory."""
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')

    app = Flask(__name__)
    app.config.from_object(config_map.get(config_name, config_map['default']))

    # Initialize extensions
    from app.extensions import db, migrate, login_manager, csrf, oauth

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    oauth.init_app(app)

    # Flask-Login config
    login_manager.login_view = 'auth.login_page'
    login_manager.login_message = 'Please sign in to access DairyFlow.'
    login_manager.login_message_category = 'info'

    # Google OAuth registration
    oauth.register(
        name='google',
        client_id=app.config['GOOGLE_CLIENT_ID'],
        client_secret=app.config['GOOGLE_CLIENT_SECRET'],
        server_metadata_url=app.config['GOOGLE_DISCOVERY_URL'],
        client_kwargs={
            'scope': 'openid email profile',
        },
    )

    # User loader
    @login_manager.user_loader
    def load_user(user_id):
        from app.models.user import User
        return db.session.get(User, int(user_id))

    # Context processor — inject current membership into all templates
    @app.context_processor
    def inject_membership():
        if current_user.is_authenticated:
            from app.models.user import Membership
            membership = Membership.query.filter_by(
                user_id=current_user.id,
                is_active=True
            ).first()
            return {
                'current_membership': membership,
                'current_org': membership.organization if membership else None,
                'user_role': membership.role if membership else None,
            }
        return {
            'current_membership': None,
            'current_org': None,
            'user_role': None,
        }

    @app.context_processor
    def inject_notifications():
        if current_user.is_authenticated:
            from app.models.user import Membership
            from app.models.system import Notification
            membership = Membership.query.filter_by(
                user_id=current_user.id,
                is_active=True
            ).first()
            if membership:
                unread_count = Notification.query.filter_by(
                    organization_id=membership.organization_id,
                    is_read=False
                ).count()
                recent_notifications = Notification.query.filter_by(
                    organization_id=membership.organization_id,
                    is_read=False
                ).order_by(Notification.created_at.desc()).limit(5).all()
                return {
                    'unread_notification_count': unread_count,
                    'recent_notifications': recent_notifications,
                }
        return {
            'unread_notification_count': 0,
            'recent_notifications': [],
        }

    # Register blueprints
    from app.auth.routes import auth_bp
    app.register_blueprint(auth_bp)

    from app.routes.main import main_bp
    app.register_blueprint(main_bp)

    from app.routes.dashboard import dashboard_bp
    app.register_blueprint(dashboard_bp)

    from app.routes.products import products_bp
    app.register_blueprint(products_bp)

    from app.routes.inventory import inventory_bp
    app.register_blueprint(inventory_bp)

    from app.routes.sales import sales_bp
    app.register_blueprint(sales_bp)

    from app.routes.purchases import purchases_bp
    app.register_blueprint(purchases_bp)

    from app.routes.suppliers import suppliers_bp
    app.register_blueprint(suppliers_bp)

    from app.routes.customers import customers_bp
    app.register_blueprint(customers_bp)

    from app.routes.expenses import expenses_bp
    app.register_blueprint(expenses_bp)

    from app.routes.employees import employees_bp
    app.register_blueprint(employees_bp)

    from app.routes.reports import reports_bp
    app.register_blueprint(reports_bp)

    from app.routes.taxes import taxes_bp
    app.register_blueprint(taxes_bp)

    from app.routes.settings import settings_bp
    app.register_blueprint(settings_bp)

    from app.routes.notifications import notifications_bp
    app.register_blueprint(notifications_bp)

    # Error handlers
    @app.errorhandler(404)
    def not_found(e):
        return render_template('errors/404.html'), 404

    @app.errorhandler(403)
    def forbidden(e):
        return render_template('errors/403.html'), 403

    @app.errorhandler(500)
    def internal_error(e):
        return render_template('errors/500.html'), 500

    return app
