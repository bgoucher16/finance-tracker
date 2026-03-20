from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, current_user

from app.extensions import db
from app.models import User, Category

auth = Blueprint("auth", __name__)


DEFAULT_CATEGORIES = [
    {"name": "Food", "color": "#ef4444"},
    {"name": "Transportation", "color": "#3b82f6"},
    {"name": "Bills", "color": "#f59e0b"},
    {"name": "Entertainment", "color": "#8b5cf6"},
    {"name": "Shopping", "color": "#10b981"},
    {"name": "Other", "color": "#6b7280"},
]


@auth.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not name or not email or not password or not confirm_password:
            flash("Please fill out all fields.", "error")
            return render_template("register.html")

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template("register.html")

        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash("An account with that email already exists.", "error")
            return render_template("register.html")

        new_user = User(name=name, email=email)
        new_user.set_password(password)

        db.session.add(new_user)
        db.session.flush()

        for category_data in DEFAULT_CATEGORIES:
            category = Category(
                name=category_data["name"],
                color=category_data["color"],
                user_id=new_user.id
            )
            db.session.add(category)

        db.session.commit()

        login_user(new_user)
        flash("Account created successfully.", "success")
        return redirect(url_for("dashboard.home"))

    return render_template("register.html")


@auth.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Please enter both email and password.", "error")
            return render_template("login.html")

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):
            login_user(user)
            flash("Logged in successfully.", "success")
            return redirect(url_for("dashboard.home"))

        flash("Invalid email or password.", "error")
        return render_template("login.html")

    return render_template("login.html")


@auth.route("/logout")
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))