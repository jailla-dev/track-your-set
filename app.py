"""
Track Your Set (TYS) - income and expense tracker for independent creatives.
Stack: Python + Flask + SQLite.
"""
import csv
import io
import os
import sqlite3
from datetime import date, datetime

from flask import (Flask, Response, flash, g, redirect, render_template,
                   request, url_for)

app = Flask(__name__)
app.secret_key = "tys-dev-secret"  # needed for flash messages
DB_PATH = os.environ.get("TYS_DB", os.path.join(os.path.dirname(__file__), "tys.db"))

TAX_RATE = 0.25  # rough estimate of what to stash for taxes

CATEGORIES = {
    "income": ["Brand deals", "Streaming and tips", "Client work", "Merch",
               "Show money", "Beats and content sales", "Other"],
    "expense": ["Equipment", "Software", "Studio time", "Content and photoshoots",
                "Wardrobe", "Promo and ads", "Platform fees", "Other"],
}


# ---------- database helpers ----------
def get_db():
    """One database connection per request."""
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create the tables if they do not exist yet."""
    db = sqlite3.connect(DB_PATH)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT NOT NULL CHECK (type IN ('income', 'expense')),
            category TEXT NOT NULL,
            amount REAL NOT NULL CHECK (amount > 0),
            date TEXT NOT NULL,          -- stored as YYYY-MM-DD
            note TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        INSERT OR IGNORE INTO settings (key, value) VALUES ('goal', '3000');
    """)
    db.commit()
    db.close()


def money(value):
    return f"${value:,.2f}"


app.jinja_env.filters["money"] = money


def validate_entry(form):
    """Check the add/edit form. Returns (clean_data, error_message)."""
    kind = form.get("type", "")
    category = form.get("category", "")
    note = form.get("note", "").strip()[:200]
    if kind not in CATEGORIES:
        return None, "Pick income or expense."
    if category not in CATEGORIES[kind]:
        return None, "Pick a category."
    try:
        amount = round(float(form.get("amount", "")), 2)
    except ValueError:
        return None, "Enter the amount as a number, like 150 or 24.99."
    if amount <= 0:
        return None, "Amount has to be more than $0."
    try:
        day = datetime.strptime(form.get("date", ""), "%Y-%m-%d").date().isoformat()
    except ValueError:
        return None, "Pick a valid date."
    return {"type": kind, "category": category, "amount": amount,
            "date": day, "note": note}, None


# ---------- pages ----------
def month_choices(db):
    """Last 12 months (always shown) plus any older month that has entries."""
    today = date.today()
    months, y, m = set(), today.year, today.month
    for _ in range(12):
        months.add(f"{y}-{m:02d}")
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    months |= {r["m"] for r in db.execute("SELECT DISTINCT substr(date, 1, 7) AS m FROM entries")}
    return [(v, datetime.strptime(v, "%Y-%m").strftime("%B %Y"))
            for v in sorted(months, reverse=True)]


@app.route("/")
def index():
    db = get_db()
    this_month = date.today().strftime("%Y-%m")
    month = request.args.get("month", this_month)      # "all" or YYYY-MM
    category = request.args.get("category", "")

    # Summary for the chosen month (not affected by the category filter)
    month_like = "%" if month == "all" else month + "%"
    totals = {r["type"]: r["total"] for r in db.execute(
        "SELECT type, SUM(amount) AS total FROM entries WHERE date LIKE ? GROUP BY type",
        (month_like,))}
    income = totals.get("income", 0) or 0
    expenses = totals.get("expense", 0) or 0
    net = income - expenses
    tax_stash = max(net, 0) * TAX_RATE

    top = db.execute(
        "SELECT category, SUM(amount) AS total FROM entries "
        "WHERE type = 'income' AND date LIKE ? GROUP BY category ORDER BY total DESC LIMIT 1",
        (month_like,)).fetchone()

    goal = float(db.execute("SELECT value FROM settings WHERE key = 'goal'").fetchone()["value"])
    goal_pct = min(100, round(income / goal * 100)) if goal > 0 else 0

    # Entries are grouped: one list for income, one for expenses
    def entries_of(kind):
        sql = "SELECT * FROM entries WHERE type = ? AND date LIKE ?"
        params = [kind, month_like]
        if category:
            sql += " AND category = ?"
            params.append(category)
        sql += " ORDER BY date DESC, id DESC"
        return db.execute(sql, params).fetchall()

    return render_template(
        "index.html", income_entries=entries_of("income"),
        expense_entries=entries_of("expense"), income=income, expenses=expenses,
        net=net, tax_stash=tax_stash, top=top, goal=goal, goal_pct=goal_pct,
        month=month, month_options=month_choices(db), category=category,
        all_categories=sorted(set(CATEGORIES["income"] + CATEGORIES["expense"])),
        tax_rate=int(TAX_RATE * 100),
        month_label=("All time" if month == "all" else
                     datetime.strptime(month, "%Y-%m").strftime("%B %Y")))


@app.route("/learn")
def learn():
    return render_template("learn.html", tax_rate=int(TAX_RATE * 100))


@app.route("/add", methods=["GET", "POST"])
def add():
    if request.method == "POST":
        data, error = validate_entry(request.form)
        if error:
            flash(error, "error")
            return render_template("form.html", mode="add", entry=request.form,
                                   categories=CATEGORIES)
        db = get_db()
        db.execute("INSERT INTO entries (type, category, amount, date, note) "
                   "VALUES (:type, :category, :amount, :date, :note)", data)
        db.commit()
        if data["type"] == "income":
            flash(f"Bag secured. {money(data['amount'])} added.", "success")
        else:
            flash(f"Logged. {money(data['amount'])} out, receipts don't lie.", "success")
        return redirect(url_for("index", month=data["date"][:7]))
    entry = {"type": request.args.get("type", "income"), "date": date.today().isoformat()}
    return render_template("form.html", mode="add", entry=entry, categories=CATEGORIES)


@app.route("/edit/<int:entry_id>", methods=["GET", "POST"])
def edit(entry_id):
    db = get_db()
    entry = db.execute("SELECT * FROM entries WHERE id = ?", (entry_id,)).fetchone()
    if entry is None:
        flash("That entry doesn't exist anymore.", "error")
        return redirect(url_for("index"))
    if request.method == "POST":
        data, error = validate_entry(request.form)
        if error:
            flash(error, "error")
            return render_template("form.html", mode="edit", entry=request.form,
                                   entry_id=entry_id, categories=CATEGORIES)
        data["id"] = entry_id
        db.execute("UPDATE entries SET type=:type, category=:category, amount=:amount, "
                   "date=:date, note=:note WHERE id=:id", data)
        db.commit()
        flash("Updated. We're clean.", "success")
        return redirect(url_for("index", month=data["date"][:7]))
    return render_template("form.html", mode="edit", entry=dict(entry),
                           entry_id=entry_id, categories=CATEGORIES)


@app.route("/delete/<int:entry_id>", methods=["POST"])
def delete(entry_id):
    db = get_db()
    db.execute("DELETE FROM entries WHERE id = ?", (entry_id,))
    db.commit()
    flash("Deleted. Like it never happened.", "success")
    return redirect(request.referrer or url_for("index"))


@app.route("/goal", methods=["POST"])
def set_goal():
    try:
        goal = float(request.form.get("goal", ""))
        if goal <= 0:
            raise ValueError
    except ValueError:
        flash("Goal has to be a number above $0.", "error")
        return redirect(request.referrer or url_for("index"))
    db = get_db()
    db.execute("UPDATE settings SET value = ? WHERE key = 'goal'", (str(goal),))
    db.commit()
    flash(f"New goal set: {money(goal)} a month. Let's get it.", "success")
    return redirect(request.referrer or url_for("index"))


@app.route("/export.csv")
def export_csv():
    """Download every entry as a CSV (for a tax preparer or proof of income)."""
    rows = get_db().execute(
        "SELECT date, type, category, amount, note FROM entries ORDER BY date").fetchall()
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["Date", "Type", "Category", "Amount", "Note"])
    for r in rows:
        writer.writerow([r["date"], r["type"], r["category"], f"{r['amount']:.2f}", r["note"]])
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=tys-entries.csv"})


init_db()

if __name__ == "__main__":
    app.run(debug=True)
