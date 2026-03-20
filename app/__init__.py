from flask import Flask

from app.extensions import db, migrate, login_manager




def create_app():
    app = Flask(__name__)

    # Basic config
    app.config["SECRET_KEY"] = "change-this-later"
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///finance_tracker.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SECRET_KEY"] = "change-this-later"

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)

    # Import models so Flask-Login can use User
    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # Register blueprints
    from app.routes.auth import auth
    from app.routes.dashboard import dashboard
    from app.routes.expenses import expenses
    from app.routes.budgets import budgets
    from app.routes.plaid_routes import plaid_bp

    app.register_blueprint(auth)
    app.register_blueprint(dashboard)
    app.register_blueprint(expenses)
    app.register_blueprint(budgets)
    app.register_blueprint(plaid_bp)

    return app