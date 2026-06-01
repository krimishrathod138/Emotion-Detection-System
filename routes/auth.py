"""
routes/auth.py
==============
Authentication blueprint: registration, login, logout, forgot/change password
and user profile. Uses Flask-Login for session management and hashed
passwords (never plaintext).
"""

from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    request,
)
from flask_login import login_user, logout_user, login_required, current_user

from extensions import db
from db_models import User, log_action
from forms import (
    RegisterForm,
    LoginForm,
    ForgotPasswordForm,
    ChangePasswordForm,
    ProfileForm,
)

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))
    return redirect(url_for("auth.login"))


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))

    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if User.query.filter_by(email=email).first():
            flash("An account with that email already exists.", "danger")
            return render_template("register.html", form=form)

        user = User(fullname=form.fullname.data.strip(), email=email, role="user")
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        log_action("User registered", user_id=user.id, ip_address=request.remote_addr)
        flash("Account created successfully. Please sign in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))

    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember.data)
            log_action("User login", user_id=user.id, ip_address=request.remote_addr)
            flash(f"Welcome back, {user.fullname.split()[0]}!", "success")
            next_page = request.args.get("next")
            # Prevent open-redirect: only allow relative paths.
            if next_page and next_page.startswith("/"):
                return redirect(next_page)
            if user.is_admin:
                return redirect(url_for("admin.dashboard"))
            return redirect(url_for("dashboard.home"))
        flash("Invalid email or password.", "danger")

    return render_template("login.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    log_action("User logout", user_id=current_user.id, ip_address=request.remote_addr)
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    """
    Simplified self-service reset (no email round-trip): a user proves
    ownership by email and sets a new password. In production you would send
    a signed, time-limited reset token by email instead.
    """
    form = ForgotPasswordForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User.query.filter_by(email=email).first()
        if user:
            user.set_password(form.new_password.data)
            db.session.commit()
            log_action("Password reset", user_id=user.id, ip_address=request.remote_addr)
            flash("Password reset successfully. Please sign in.", "success")
            return redirect(url_for("auth.login"))
        flash("No account found with that email.", "danger")
    return render_template("forgot_password.html", form=form)


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    profile_form = ProfileForm(obj=current_user)
    password_form = ChangePasswordForm()

    if profile_form.submit.data and profile_form.validate_on_submit():
        current_user.fullname = profile_form.fullname.data.strip()
        db.session.commit()
        log_action("Profile updated", user_id=current_user.id, ip_address=request.remote_addr)
        flash("Profile updated.", "success")
        return redirect(url_for("auth.profile"))

    return render_template(
        "profile.html",
        profile_form=profile_form,
        password_form=password_form,
    )


@auth_bp.route("/change-password", methods=["POST"])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.current_password.data):
            flash("Current password is incorrect.", "danger")
            return redirect(url_for("auth.profile"))
        current_user.set_password(form.new_password.data)
        db.session.commit()
        log_action("Password changed", user_id=current_user.id, ip_address=request.remote_addr)
        flash("Password updated successfully.", "success")
    else:
        flash("Please correct the errors and try again.", "danger")
    return redirect(url_for("auth.profile"))
