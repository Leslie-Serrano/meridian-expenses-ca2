"""
Meridian Expenses — staff expense portal.

*** INTENTIONALLY VULNERABLE. TEACHING ARTEFACT. ***
Issued for CCT MSc Cybersecurity, Secure Programming and Scripting, CA1.
Do not deploy. Do not expose beyond localhost. Contains no real data.

There are more than six distinct, independently exploitable defects in this
file and its siblings. They are not marked.
"""
import csv
import io
import json
import os
import re
import secrets
import sqlite3

from flask import (
    Flask,
    Response,
    abort,
    g,
    redirect,
    render_template,
    request,
    session,
    send_from_directory,
    url_for
)

from werkzeug.security import check_password_hash

app = Flask(__name__)
# Intentionally insecure configuration for CA2 laboratory demonstration.
# Synthetic value only. Never use in production.
app.secret_key = "CA2-DEMO-NOT-A-REAL-SECRET"
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "expenses.db")


def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close(_exc):
    d = g.pop("db", None)
    if d is not None:
        d.close()

def get_csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)

    return session["csrf_token"]


def validate_csrf():
    expected = session.get("csrf_token")
    supplied = request.form.get("csrf_token", "")

    if not expected or not secrets.compare_digest(
        expected, supplied
    ):
        abort(403)


@app.context_processor
def inject_csrf_token():
    return {"csrf_token": get_csrf_token}


@app.route("/", methods=["GET"])
def index():
    if "uid" not in session:
        return redirect(url_for("login"))
    rows = db().execute(
        "SELECT * FROM claims WHERE user_id = ? ORDER BY id DESC",
    (session["uid"],)
    ).fetchall()
    return render_template("index.html", claims=rows, user=session.get("name"))



@app.route("/login", methods=["GET", "POST"])
def login():
    error = None

    if request.method == "POST":
        u = request.form.get("username", "")
        p = request.form.get("password", "")

        row = db().execute(
            "SELECT id, name, role, password "
            "FROM users WHERE username = ?",
            (u,)
        ).fetchone()

        if row and check_password_hash(row["password"], p):
            session.clear()
            session["uid"] = row["id"]
            session["name"] = row["name"]
            session["role"] = row["role"]

            return redirect(url_for("index"))

        error = "Invalid username or password."

    return render_template("login.html", error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/claim/<int:cid>")
def claim(cid):
    if "uid" not in session:
        return redirect(url_for("login"))

    role = session.get("role")

    if role in ("admin", "finance"):
        row = db().execute(
            "SELECT * FROM claims WHERE id = ?",
            (cid,)
        ).fetchone()

    elif role == "staff":
        row = db().execute(
            "SELECT * FROM claims WHERE id = ? AND user_id = ?",
            (cid, session["uid"])
        ).fetchone()

    else:
        return "Forbidden", 403

    if row is None:
        return "Not found", 404

    return render_template("claim.html", c=row)



@app.route("/claim/new", methods=["POST"])
def new_claim():
    if "uid" not in session:
        abort(401)

    if session.get("role") not in ("staff", "finance", "admin"):
        abort(403)

    validate_csrf()

    merchant = request.form.get("merchant", "").strip()
    note = request.form.get("note", "").strip()

    try:
        amount = float(request.form.get("amount", ""))
    except ValueError:
        abort(400)

    if not merchant or not (0 < amount <= 100000):
        abort(400)

    db().execute(
        "INSERT INTO claims "
        "(user_id, merchant, amount, note, status) "
        "VALUES (?, ?, ?, ?, 'pending')",
        (session["uid"], merchant, amount, note)
    )

    db().commit()

    return redirect(url_for("index"))


@app.route("/receipt")
def receipt():
    if "uid" not in session:
        abort(401)

    name = request.args.get("f", "")

    match = re.fullmatch(r"claim-([1-9]\d*)\.txt", name)

    if not match:
        abort(400)

    claim_id = int(match.group(1))

    row = db().execute(
        "SELECT user_id FROM claims WHERE id = ?",
        (claim_id,)
    ).fetchone()

    if row is None:
        abort(404)

    role = session.get("role")

    if role not in ("staff", "finance", "admin"):
        abort(403)

    if role == "staff" and row["user_id"] != session["uid"]:
        abort(403)

    return send_from_directory(
        os.path.join(app.root_path, "receipts"),
        name
    )



@app.route("/export")
def export():
    if "uid" not in session:
        abort(401)

    if session.get("role") not in ("admin", "finance"):
        abort(403)

    month = request.args.get("month", "2026-09")

    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month):
        abort(400)

    rows = db().execute(
        "SELECT id, user_id, merchant, amount, note, status "
        "FROM claims"
    ).fetchall()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "id", "user_id", "merchant",
        "amount", "note", "status"
    ])

    for row in rows:
        writer.writerow(tuple(row))

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
                f'attachment; filename="expenses-{month}.csv"'
        }
    )


@app.route("/prefs", methods=["POST"])
def prefs():
    if "uid" not in session:
        abort(401)
    
    validate_csrf()

    raw = request.form.get("prefs", "")

    if len(raw) > 4096:
        abort(400)

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        abort(400)

    if not isinstance(data, dict):
        abort(400)

    if set(data) != {"theme"}:
        abort(400)

    if data["theme"] not in ("light", "dark"):
        abort(400)

    session["prefs"] = data

    return redirect(url_for("index"))

@app.route("/admin/users")
def admin_users():
    if "uid" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "admin":
        abort(403)

    rows = db().execute(
        "SELECT id, username, name, role FROM users"
    ).fetchall()

    return render_template("admin.html", users=rows)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)