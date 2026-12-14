import json
import math
import os
import re
import secrets
import sqlite3
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

from flask import (Flask, abort, flash, g, redirect, render_template, request,
                   session, url_for)

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config["DATABASE"] = Path(__file__).parent / "journal.db"

ACCOUNT_ID = 1  # this version has a single user
TICKER_PATTERN = re.compile(r"[A-Z]{1,5}([.-][A-Z]{1,2})?")


# ---------- database ----------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_error):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def get_strategies():
    return get_db().execute(
        "SELECT id, name FROM strategies WHERE account_id = ? ORDER BY name",
        (ACCOUNT_ID,)).fetchall()


def get_trades():
    return get_db().execute(
        """SELECT t.*, s.name AS strategy,
                  ROUND((t.exit_price - t.entry_price) * t.quantity, 2) AS pnl
           FROM trades t JOIN strategies s ON s.id = t.strategy_id
           WHERE t.account_id = ?
           ORDER BY t.exit_date DESC, t.id DESC""",
        (ACCOUNT_ID,)).fetchall()


# ---------- protection against forged form posts ----------
def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


app.jinja_env.globals["csrf_token"] = csrf_token


@app.before_request
def check_csrf():
    if request.method == "POST":
        sent = request.form.get("csrf", "")
        if not sent or sent != session.get("csrf"):
            abort(400)


@app.template_filter("money")
def money(value):
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value):,.2f}"


# ---------- form validation ----------
def validate_trade(form):
    """Return (clean_values, error_messages)."""
    data, errors = {}, []

    data["ticker"] = form.get("ticker", "").strip().upper()
    if not TICKER_PATTERN.fullmatch(data["ticker"]):
        errors.append("Ticker must be 1-5 letters, such as AAPL or BRK.B.")

    for field, label in (("entry_price", "Entry price"), ("exit_price", "Exit price")):
        try:
            data[field] = float(form.get(field, ""))
            if not math.isfinite(data[field]) or data[field] <= 0:
                raise ValueError
        except ValueError:
            errors.append(f"{label} must be a number above zero.")

    try:
        data["quantity"] = int(form.get("quantity", ""))
        if not 0 < data["quantity"] <= 1_000_000_000:
            raise ValueError
    except ValueError:
        errors.append("Quantity must be a whole number of shares above zero.")

    try:
        entry = date.fromisoformat(form.get("entry_date", ""))
        exit_ = date.fromisoformat(form.get("exit_date", ""))
        data["entry_date"], data["exit_date"] = entry.isoformat(), exit_.isoformat()
        if exit_ < entry:
            errors.append("Exit date cannot be before entry date.")
        if exit_ > date.today():
            errors.append("Exit date cannot be in the future for a closed trade.")
    except ValueError:
        errors.append("Enter both an entry date and an exit date.")

    valid_ids = {str(s["id"]) for s in get_strategies()}
    if form.get("strategy_id") in valid_ids:
        data["strategy_id"] = int(form["strategy_id"])
    else:
        errors.append("Choose a strategy.")

    data["notes"] = form.get("notes", "").strip()[:1000]
    return data, errors


# ---------- pages ----------
@app.route("/")
def home():
    return render_template("home.html")


@app.route("/trades/new", methods=["GET", "POST"])
def new_trade():
    return trade_form()


@app.route("/trades/<int:trade_id>/edit", methods=["GET", "POST"])
def edit_trade(trade_id):
    trade = get_db().execute(
        "SELECT * FROM trades WHERE id = ? AND account_id = ?",
        (trade_id, ACCOUNT_ID)).fetchone()
    if trade is None:
        abort(404)
    return trade_form(trade)


def trade_form(trade=None):
    """Shared by the New Trade and Edit Trade pages."""
    values = dict(trade) if trade else {}
    errors = []

    if request.method == "POST":
        values = request.form.to_dict()
        data, errors = validate_trade(request.form)
        if not errors:
            db = get_db()
            if trade:
                db.execute(
                    """UPDATE trades SET strategy_id=:strategy_id, ticker=:ticker,
                       entry_price=:entry_price, exit_price=:exit_price,
                       quantity=:quantity, entry_date=:entry_date,
                       exit_date=:exit_date, notes=:notes
                       WHERE id=:id AND account_id=:account_id""",
                    {**data, "id": trade["id"], "account_id": ACCOUNT_ID})
            else:
                db.execute(
                    """INSERT INTO trades (account_id, strategy_id, ticker,
                       entry_price, exit_price, quantity, entry_date, exit_date, notes)
                       VALUES (:account_id, :strategy_id, :ticker, :entry_price,
                       :exit_price, :quantity, :entry_date, :exit_date, :notes)""",
                    {**data, "account_id": ACCOUNT_ID})
            db.commit()
            flash("Trade updated." if trade else "Trade saved.")
            return redirect(url_for("journal"))

    return render_template("trade_form.html", values=values, errors=errors,
                           editing=trade is not None, strategies=get_strategies(),
                           today=date.today().isoformat())


@app.route("/journal")
def journal():
    return render_template("journal.html", trades=get_trades(),
                           strategies=get_strategies())


@app.route("/dashboard")
def dashboard():
    trades = get_trades()
    count = len(trades)
    wins = sum(1 for t in trades if t["pnl"] > 0)
    total = round(sum(t["pnl"] for t in trades), 2)
    win_rate = wins / count * 100 if count else None
    return render_template("dashboard.html", count=count, wins=wins,
                           total=total, win_rate=win_rate)


# ---------- external Web API ----------
def fetch_quote(symbol):
    """Return (quote, error_message) from Alpha Vantage GLOBAL_QUOTE."""
    key = os.environ.get("ALPHAVANTAGE_API_KEY")
    if not key:
        return None, "No API key set. See the README to add ALPHAVANTAGE_API_KEY."

    query = urllib.parse.urlencode(
        {"function": "GLOBAL_QUOTE", "symbol": symbol, "apikey": key})
    try:
        with urllib.request.urlopen(
                f"https://www.alphavantage.co/query?{query}", timeout=10) as reply:
            payload = json.load(reply)
    except (OSError, ValueError):
        return None, "Could not reach Alpha Vantage. Try again later."

    quote = payload.get("Global Quote")
    if quote:
        # API names look like "05. price"; drop the number prefix
        return {name.split(". ", 1)[-1]: value for name, value in quote.items()}, None
    if "Note" in payload or "Information" in payload:
        return None, "Alpha Vantage refused the request (often the daily limit)."
    return None, f"No quote found for {symbol}."


@app.route("/lookup")
def lookup():
    symbol = request.args.get("symbol", "").strip().upper()
    quote = error = None
    if symbol:
        if TICKER_PATTERN.fullmatch(symbol):
            quote, error = fetch_quote(symbol)
        else:
            error = "Enter a ticker such as AAPL."
    return render_template("lookup.html", symbol=symbol, quote=quote, error=error)


if __name__ == "__main__":
    if not Path(app.config["DATABASE"]).exists():
        from init_db import init_db
        init_db(app.config["DATABASE"])
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
