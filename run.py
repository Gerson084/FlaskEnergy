"""
EnergyGrid Flask Application - Entry Point
Simulador de consumo de energía con redistribución automática/manual
"""
import os
import sys
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def create_app():
    """Factory function to create the Flask app"""
    # Use absolute paths for cross-platform compatibility (Windows, Linux, macOS)
    base_dir = os.path.dirname(os.path.abspath(__file__))
    template_folder = os.path.join(base_dir, 'app', 'templates')
    static_folder = os.path.join(base_dir, 'app', 'static')
    
    app = Flask(__name__, template_folder=template_folder, static_folder=static_folder)
    
    # Configuration
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv(
        'DATABASE_URL',
        'mysql+pymysql://root:@localhost/energy_grid'
    )
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    app.config['JSON_SORT_KEYS'] = False
    
    # Initialize extensions
    from app.database import db
    db.init_app(app)
    
    migrate = Migrate(app, db)
    
    # Register blueprints
    from app.routes.main import main_bp
    from app.routes.auth import auth_bp
    from app.routes.admin import admin_bp
    from app.routes.usuarios import usuarios_bp
    from app.routes.distritos import distritos_bp
    from app.routes.subestaciones import subestaciones_bp
    from app.routes.consumo import consumo_bp
    from app.routes.redistribuciones import redistribuciones_bp
    from app.routes.logs import logs_bp
    
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(usuarios_bp)
    app.register_blueprint(distritos_bp)
    app.register_blueprint(subestaciones_bp)
    app.register_blueprint(consumo_bp)
    app.register_blueprint(redistribuciones_bp)
    app.register_blueprint(logs_bp)
    
    # Create tables
    with app.app_context():
        db.create_all()
    
    return app

if __name__ == '__main__':
    app = create_app()
    debug = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'
    app.run(
        host='0.0.0.0',
        port=int(os.getenv('FLASK_PORT', 5000)),
        debug=debug
    )
