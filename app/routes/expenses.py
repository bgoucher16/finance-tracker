from datetime import datetime
from io import StringIO
from decimal import Decimal, InvalidOperation
import csv

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    make_response,
    session,
)
from flask_login import login_required, current_user

from app.extensions import db
from app.models import Expense, Category

expenses = Blueprint("expenses", __name__)


def normalize_category_name(name):
    return (name or "").strip().lower()


def get_user_categories_map():
    categories = Category.query.filter_by(user_id=current_user.id).all()
    return {normalize_category_name(category.name): category for category in categories}


def parse_date(date_str):
    for fmt in ("%Y-%m-%d", "%m/%d/%Y"):
        try:
            return datetime.strptime(date_str, fmt).date()
        except ValueError:
            continue
    return None


def is_duplicate_expense(user_id, amount, transaction_date, category_id, exclude_expense_id=None):
    query = Expense.query.filter_by(
        user_id=user_id,
        amount=amount,
        transaction_date=transaction_date,
        category_id=category_id,
    )

    if exclude_expense_id is not None:
        query = query.filter(Expense.id != exclude_expense_id)

    return query.first() is not None


@expenses.route("/expenses")
@login_required
def expense_list():
    selected_category = request.args.get("category", "").strip()
    selected_month = request.args.get("month", "").strip()

    query = Expense.query.filter_by(user_id=current_user.id)

    if selected_category.isdigit():
        query = query.filter(Expense.category_id == int(selected_category))

    if selected_month:
        try:
            year, month = map(int, selected_month.split("-"))
            query = query.filter(
                db.extract("year", Expense.transaction_date) == year,
                db.extract("month", Expense.transaction_date) == month,
            )
        except ValueError:
            flash("Invalid month filter.", "error")

    all_expenses = query.order_by(
        Expense.transaction_date.desc(),
        Expense.id.desc()
    ).all()

    categories = Category.query.filter_by(
        user_id=current_user.id
    ).order_by(Category.name.asc()).all()

    return render_template(
        "expenses.html",
        expenses=all_expenses,
        categories=categories,
        selected_category=selected_category,
        selected_month=selected_month,
    )


@expenses.route("/expenses/export")
@login_required
def export_expenses():
    selected_category = request.args.get("category", "").strip()
    selected_month = request.args.get("month", "").strip()

    query = Expense.query.filter_by(user_id=current_user.id)

    if selected_category.isdigit():
        query = query.filter(Expense.category_id == int(selected_category))

    if selected_month:
        try:
            year, month = map(int, selected_month.split("-"))
            query = query.filter(
                db.extract("year", Expense.transaction_date) == year,
                db.extract("month", Expense.transaction_date) == month,
            )
        except ValueError:
            flash("Invalid month filter for export.", "error")
            return redirect(url_for("expenses.expense_list"))

    exported_expenses = query.order_by(
        Expense.transaction_date.desc(),
        Expense.id.desc()
    ).all()

    output = StringIO()
    writer = csv.writer(output)

    writer.writerow(["Date", "Category", "Description", "Amount"])

    for expense in exported_expenses:
        writer.writerow([
            expense.transaction_date.strftime("%Y-%m-%d"),
            expense.category.name if expense.category else "",
            expense.description or "",
            f"{expense.amount:.2f}",
        ])

    csv_data = output.getvalue()
    output.close()

    response = make_response(csv_data)
    response.headers["Content-Disposition"] = "attachment; filename=expenses_export.csv"
    response.headers["Content-Type"] = "text/csv"

    return response


@expenses.route("/expenses/add", methods=["GET", "POST"])
@login_required
def add_expense():
    categories = Category.query.filter_by(
        user_id=current_user.id
    ).order_by(Category.name.asc()).all()

    if request.method == "POST":
        amount_raw = request.form.get("amount", "").strip()
        description = request.form.get("description", "").strip()
        transaction_date_raw = request.form.get("transaction_date", "").strip()
        category_id_raw = request.form.get("category_id", "").strip()

        if not amount_raw or not transaction_date_raw or not category_id_raw:
            flash("Amount, date, and category are required.", "error")
            return render_template("add_expense.html", categories=categories)

        try:
            amount = float(amount_raw)
            if amount <= 0:
                raise ValueError
        except ValueError:
            flash("Amount must be a valid positive number.", "error")
            return render_template("add_expense.html", categories=categories)

        try:
            transaction_date = datetime.strptime(transaction_date_raw, "%Y-%m-%d").date()
        except ValueError:
            flash("Transaction date must be valid.", "error")
            return render_template("add_expense.html", categories=categories)

        category = Category.query.filter_by(
            id=category_id_raw,
            user_id=current_user.id,
        ).first()

        if not category:
            flash("Invalid category selected.", "error")
            return render_template("add_expense.html", categories=categories)

        if is_duplicate_expense(
            user_id=current_user.id,
            amount=amount,
            transaction_date=transaction_date,
            category_id=category.id,
        ):
            flash("This expense looks like a duplicate and was not added.", "error")
            return render_template("add_expense.html", categories=categories)

        new_expense = Expense(
            amount=amount,
            description=description,
            transaction_date=transaction_date,
            user_id=current_user.id,
            category_id=category.id,
        )

        db.session.add(new_expense)
        db.session.commit()

        flash("Expense added successfully.", "success")
        return redirect(url_for("expenses.expense_list"))

    return render_template("add_expense.html", categories=categories)


@expenses.route("/expenses/edit/<int:expense_id>", methods=["GET", "POST"])
@login_required
def edit_expense(expense_id):
    expense = Expense.query.filter_by(
        id=expense_id,
        user_id=current_user.id
    ).first_or_404()

    categories = Category.query.filter_by(
        user_id=current_user.id
    ).order_by(Category.name.asc()).all()

    if request.method == "POST":
        amount_raw = request.form.get("amount", "").strip()
        description = request.form.get("description", "").strip()
        transaction_date_raw = request.form.get("transaction_date", "").strip()
        category_id_raw = request.form.get("category_id", "").strip()

        if not amount_raw or not transaction_date_raw or not category_id_raw:
            flash("Amount, date, and category are required.", "error")
            return render_template(
                "edit_expense.html",
                expense=expense,
                categories=categories
            )

        try:
            amount = float(amount_raw)
            if amount <= 0:
                raise ValueError
        except ValueError:
            flash("Amount must be a valid positive number.", "error")
            return render_template(
                "edit_expense.html",
                expense=expense,
                categories=categories
            )

        try:
            transaction_date = datetime.strptime(transaction_date_raw, "%Y-%m-%d").date()
        except ValueError:
            flash("Transaction date must be valid.", "error")
            return render_template(
                "edit_expense.html",
                expense=expense,
                categories=categories
            )

        category = Category.query.filter_by(
            id=category_id_raw,
            user_id=current_user.id,
        ).first()

        if not category:
            flash("Invalid category selected.", "error")
            return render_template(
                "edit_expense.html",
                expense=expense,
                categories=categories
            )

        if is_duplicate_expense(
            user_id=current_user.id,
            amount=amount,
            transaction_date=transaction_date,
            category_id=category.id,
            exclude_expense_id=expense.id,
        ):
            flash("Updating this expense would create a duplicate.", "error")
            return render_template(
                "edit_expense.html",
                expense=expense,
                categories=categories
            )

        expense.amount = amount
        expense.description = description
        expense.transaction_date = transaction_date
        expense.category_id = category.id

        db.session.commit()

        flash("Expense updated successfully.", "success")
        return redirect(url_for("expenses.expense_list"))

    return render_template(
        "edit_expense.html",
        expense=expense,
        categories=categories
    )


@expenses.route("/expenses/delete/<int:expense_id>", methods=["POST"])
@login_required
def delete_expense(expense_id):
    expense = Expense.query.filter_by(
        id=expense_id,
        user_id=current_user.id
    ).first_or_404()

    db.session.delete(expense)
    db.session.commit()

    flash("Expense deleted successfully.", "info")
    return redirect(url_for("expenses.expense_list"))


@expenses.route("/expenses/import", methods=["GET", "POST"])
@login_required
def import_expenses():
    if request.method == "POST":
        uploaded_file = request.files.get("csv_file")

        if not uploaded_file or uploaded_file.filename == "":
            flash("Please choose a CSV file to upload.", "error")
            return render_template("import_expenses.html")

        if not uploaded_file.filename.lower().endswith(".csv"):
            flash("Only CSV files are supported.", "error")
            return render_template("import_expenses.html")

        try:
            file_content = uploaded_file.read().decode("utf-8-sig")
        except UnicodeDecodeError:
            flash("Could not read the file. Please upload a valid UTF-8 CSV.", "error")
            return render_template("import_expenses.html")

        csv_stream = StringIO(file_content)
        reader = csv.DictReader(csv_stream)

        required_columns = {"Date", "Category", "Description", "Amount"}
        csv_columns = set(reader.fieldnames or [])

        if not required_columns.issubset(csv_columns):
            flash(
                "CSV must include these columns: Date, Category, Description, Amount.",
                "error",
            )
            return render_template("import_expenses.html")

        categories_map = get_user_categories_map()
        preview_rows = []

        for index, row in enumerate(reader, start=2):
            date_raw = (row.get("Date") or "").strip()
            category_raw = (row.get("Category") or "").strip()
            description_raw = (row.get("Description") or "").strip()
            amount_raw = (row.get("Amount") or "").strip()

            if not date_raw and not category_raw and not description_raw and not amount_raw:
                continue

            row_errors = []

            parsed_date = parse_date(date_raw)
            if not parsed_date:
                row_errors.append("Invalid date format (use YYYY-MM-DD or MM/DD/YYYY).")

            try:
                parsed_amount = Decimal(amount_raw)
                if parsed_amount <= 0:
                    row_errors.append("Amount must be greater than 0.")
            except (InvalidOperation, ValueError):
                row_errors.append("Invalid amount.")
                parsed_amount = None

            matched_category = categories_map.get(normalize_category_name(category_raw))
            if not matched_category:
                row_errors.append(f"Category '{category_raw}' does not exist.")

            is_duplicate = False
            if parsed_date and parsed_amount is not None and matched_category:
                is_duplicate = is_duplicate_expense(
                    user_id=current_user.id,
                    amount=float(parsed_amount),
                    transaction_date=parsed_date,
                    category_id=matched_category.id,
                )
                if is_duplicate:
                    row_errors.append("Duplicate expense already exists.")

            preview_rows.append({
                "row_number": index,
                "date": parsed_date.strftime("%Y-%m-%d") if parsed_date else date_raw,
                "category": category_raw,
                "description": description_raw,
                "amount": amount_raw,
                "is_valid": len(row_errors) == 0,
                "is_duplicate": is_duplicate,
                "errors": row_errors,
            })

        valid_count = sum(1 for row in preview_rows if row["is_valid"])
        duplicate_count = sum(1 for row in preview_rows if row.get("is_duplicate"))

        if not preview_rows:
            flash("The uploaded CSV was empty.", "error")
            return render_template("import_expenses.html")

        session["expense_import_preview"] = preview_rows

        if valid_count == 0:
            flash("No valid rows found in the CSV.", "error")
        else:
            flash(
                f"Preview generated. {valid_count} valid row(s) ready to import. "
                f"{duplicate_count} duplicate row(s) will be skipped.",
                "info"
            )

        return render_template(
            "import_preview.html",
            preview_rows=preview_rows,
            valid_count=valid_count,
            duplicate_count=duplicate_count,
        )

    return render_template("import_expenses.html")


@expenses.route("/expenses/import/confirm", methods=["POST"])
@login_required
def confirm_import_expenses():
    preview_rows = session.get("expense_import_preview")

    if not preview_rows:
        flash("No import preview found. Please upload a CSV first.", "error")
        return redirect(url_for("expenses.import_expenses"))

    categories_map = get_user_categories_map()
    imported_count = 0
    skipped_duplicates = 0

    for row in preview_rows:
        if not row["is_valid"]:
            continue

        parsed_date = parse_date(row["date"])
        if not parsed_date:
            continue

        matched_category = categories_map.get(normalize_category_name(row["category"]))
        if not matched_category:
            continue

        try:
            parsed_amount = float(row["amount"])
        except ValueError:
            continue

        if is_duplicate_expense(
            user_id=current_user.id,
            amount=parsed_amount,
            transaction_date=parsed_date,
            category_id=matched_category.id,
        ):
            skipped_duplicates += 1
            continue

        new_expense = Expense(
            amount=parsed_amount,
            description=row["description"],
            transaction_date=parsed_date,
            user_id=current_user.id,
            category_id=matched_category.id,
        )

        db.session.add(new_expense)
        imported_count += 1

    db.session.commit()
    session.pop("expense_import_preview", None)

    flash(
        f"Successfully imported {imported_count} expense(s). "
        f"Skipped {skipped_duplicates} duplicate(s).",
        "success"
    )
    return redirect(url_for("expenses.expense_list"))


@expenses.route("/expenses/import/cancel", methods=["POST"])
@login_required
def cancel_import_expenses():
    session.pop("expense_import_preview", None)
    flash("Import cancelled.", "info")
    return redirect(url_for("expenses.expense_list"))