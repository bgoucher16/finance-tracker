from datetime import date

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user

from app.extensions import db
from app.models import Budget, Expense

budgets = Blueprint("budgets", __name__)


@budgets.route("/budgets", methods=["GET", "POST"])
@login_required
def budget_page():
    today = date.today()
    current_month = today.month
    current_year = today.year

    budget = Budget.query.filter_by(
        user_id=current_user.id,
        month=current_month,
        year=current_year
    ).first()

    expenses = Expense.query.filter_by(user_id=current_user.id).all()

    monthly_expenses = [
        expense for expense in expenses
        if expense.transaction_date.month == current_month
        and expense.transaction_date.year == current_year
    ]

    total_spent = sum(expense.amount for expense in monthly_expenses)
    budget_amount = budget.budget_amount if budget else 0
    remaining_budget = budget_amount - total_spent if budget else 0

    if request.method == "POST":
        budget_amount_raw = request.form.get("budget_amount", "").strip()

        if not budget_amount_raw:
            flash("Please enter a budget amount.", "error")
            return render_template(
                "budgets.html",
                budget=budget,
                total_spent=total_spent,
                remaining_budget=remaining_budget,
                current_month=current_month,
                current_year=current_year
            )

        try:
            new_budget_amount = float(budget_amount_raw)
            if new_budget_amount < 0:
                raise ValueError
        except ValueError:
            flash("Budget amount must be a valid non-negative number.", "error")
            return render_template(
                "budgets.html",
                budget=budget,
                total_spent=total_spent,
                remaining_budget=remaining_budget,
                current_month=current_month,
                current_year=current_year
            )

        if budget:
            budget.budget_amount = new_budget_amount
            flash("Budget updated successfully.", "success")
        else:
            budget = Budget(
                user_id=current_user.id,
                month=current_month,
                year=current_year,
                budget_amount=new_budget_amount
            )
            db.session.add(budget)
            flash("Budget created successfully.", "success")

        db.session.commit()
        return redirect(url_for("budgets.budget_page"))

    return render_template(
        "budgets.html",
        budget=budget,
        total_spent=total_spent,
        remaining_budget=remaining_budget,
        current_month=current_month,
        current_year=current_year
    )