"""
Database initialization and verification script.
Ensures all database tables exist before starting the application.
"""
import os
import sys

# Ensure project root is in sys.path
basedir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if basedir not in sys.path:
    sys.path.insert(0, basedir)

from app import create_app
from app.extensions import db
import app.models  # Ensure all models are registered with SQLAlchemy

def init_db(env=None):
    if env is None:
        env = os.environ.get('FLASK_ENV', 'production')
    
    print(f"[DairyFlow DB Init] Initializing database in '{env}' mode...")
    
    # Ensure instance directory exists if using SQLite
    instance_dir = os.path.join(basedir, 'instance')
    os.makedirs(instance_dir, exist_ok=True)
    
    app = create_app(env)
    with app.app_context():
        db_uri = app.config.get('SQLALCHEMY_DATABASE_URI', '')
        # Sanitize sensitive URL parts for log output
        display_uri = db_uri.split('@')[-1] if '@' in db_uri else db_uri
        print(f"[DairyFlow DB Init] Target DB: ...{display_uri}")
        
        db.create_all()
        print("[DairyFlow DB Init] All tables created / verified successfully.")

if __name__ == '__main__':
    env_arg = sys.argv[1] if len(sys.argv) > 1 else None
    init_db(env_arg)
