"""
extensions.py
=============
Flask extension singletons created here and initialised inside the app
factory (app.py). Keeping them in a separate module avoids circular imports
between the app factory, models and blueprints.
"""

from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf import CSRFProtect

# Database ORM (prevents SQL injection via parameterised queries).
db = SQLAlchemy()

# Session-based authentication.
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Please log in to access this page."
login_manager.login_message_category = "warning"

# Global CSRF protection for all POST forms.
csrf = CSRFProtect()
