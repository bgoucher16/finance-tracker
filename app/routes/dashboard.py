from datetime import date
from collections import defaultdict

from flask import Blueprint, render_template
from flask_login import login_required, current_user

from app.models import Expense, Budget

dashboard = Blueprint("dashboard", __name__)


@dashboard.route("/")
@dashboard.route("/dashboard")
@login_required
def home():
    today = date.today()
    current_month = today.month
    current_year = today.year

    expenses = Expense.query.filter_by(user_id=current_user.id).all()

    monthly_expenses = [
        e for e in expenses
        if e.transaction_date.month == current_month
        and e.transaction_date.year == current_year
    ]

    total_spent = sum(e.amount for e in monthly_expenses)

    budget = Budget.query.filter_by(
        user_id=current_user.id,
        month=current_month,
        year=current_year
    ).first()

    budget_amount = budget.budget_amount if budget else 0
    remaining_budget = budget_amount - total_spent if budget else 0

    if budget_amount > 0:
        budget_progress = min((total_spent / budget_amount) * 100, 100)
    else:
        budget_progress = 0

    category_totals = defaultdict(float)

    for expense in monthly_expenses:
        category_name = expense.category.name
        category_totals[category_name] += expense.amount

    top_category = None
    if category_totals:
        top_category = max(category_totals, key=category_totals.get)

    recent_expenses = sorted(
        monthly_expenses,
        key=lambda e: e.transaction_date,
        reverse=True
    )[:5]

    chart_labels = list(category_totals.keys())
    chart_values = list(category_totals.values())

    return render_template(
        "dashboard.html",
        total_spent=total_spent,
        budget_amount=budget_amount,
        remaining_budget=remaining_budget,
        budget_progress=budget_progress,
        top_category=top_category,
        recent_expenses=recent_expenses,
        chart_labels=chart_labels,
        chart_values=chart_values
    )