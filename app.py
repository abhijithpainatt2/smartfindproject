"""SmartFind: DBS lost and found proof-of-concept.
Flask REST API + SQLite. Run with: python app.py
"""
from flask import Flask, jsonify, request, send_from_directory
import sqlite3
from pathlib import Path
from datetime import datetime, date
import re

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "smartfind.db"
app = Flask(__name__, static_folder="static")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with get_db() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_type TEXT NOT NULL CHECK(report_type IN ('lost','found')),
            item_name TEXT NOT NULL,
            category TEXT NOT NULL,
            colour TEXT NOT NULL,
            description TEXT NOT NULL,
            location TEXT NOT NULL,
            item_date TEXT NOT NULL,
            contact_name TEXT NOT NULL,
            contact_email TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','matched','claimed','returned','closed')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS claims (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
            claimant_name TEXT NOT NULL,
            claimant_email TEXT NOT NULL,
            ownership_details TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected','returned')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """)


def error(message, status=400):
    return jsonify({"error": message}), status


def clean_text(value, field, max_len=500):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} is required.")
    value = value.strip()
    if len(value) > max_len:
        raise ValueError(f"{field} must be {max_len} characters or fewer.")
    return value


def validate_item(data):
    if not isinstance(data, dict):
        raise ValueError("A JSON object is required.")
    report_type = data.get("report_type", "lost")
    if report_type not in ("lost", "found"):
        raise ValueError("report_type must be 'lost' or 'found'.")
    fields = {
        "item_name": clean_text(data.get("item_name"), "Item name", 100),
        "category": clean_text(data.get("category"), "Category", 60),
        "colour": clean_text(data.get("colour"), "Colour", 40),
        "description": clean_text(data.get("description"), "Description", 1000),
        "location": clean_text(data.get("location"), "Location", 120),
        "contact_name": clean_text(data.get("contact_name"), "Contact name", 100),
        "contact_email": clean_text(data.get("contact_email"), "Contact email", 160),
    }
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", fields["contact_email"]):
        raise ValueError("Enter a valid contact email address.")
    item_date = clean_text(data.get("item_date"), "Date", 10)
    try:
        date.fromisoformat(item_date)
    except ValueError:
        raise ValueError("Date must use YYYY-MM-DD format.")
    fields.update(report_type=report_type, item_date=item_date)
    return fields


def row_dict(row):
    return dict(row) if row else None


@app.get("/")
def home():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "application": "SmartFind DBS"})


@app.get("/api/items")
def list_items():
    report_type = request.args.get("type")
    search = request.args.get("search", "").strip()
    status = request.args.get("status")
    query = "SELECT * FROM items WHERE 1=1"
    params = []
    if report_type in ("lost", "found"):
        query += " AND report_type = ?"; params.append(report_type)
    if status in ("open", "matched", "claimed", "returned", "closed"):
        query += " AND status = ?"; params.append(status)
    if search:
        query += " AND (item_name LIKE ? OR category LIKE ? OR colour LIKE ? OR description LIKE ? OR location LIKE ?)"
        params.extend([f"%{search}%"] * 5)
    query += " ORDER BY created_at DESC, id DESC"
    with get_db() as db:
        rows = db.execute(query, params).fetchall()
    return jsonify([row_dict(r) for r in rows])


@app.post("/api/items")
def create_item():
    try:
        item = validate_item(request.get_json(silent=True))
    except ValueError as exc:
        return error(str(exc))
    with get_db() as db:
        cur = db.execute("""INSERT INTO items
            (report_type,item_name,category,colour,description,location,item_date,contact_name,contact_email)
            VALUES (:report_type,:item_name,:category,:colour,:description,:location,:item_date,:contact_name,:contact_email)""", item)
        created = db.execute("SELECT * FROM items WHERE id=?", (cur.lastrowid,)).fetchone()
    return jsonify(row_dict(created)), 201


@app.get("/api/items/<int:item_id>")
def get_item(item_id):
    with get_db() as db:
        row = db.execute("SELECT * FROM items WHERE id=?", (item_id,)).fetchone()
    return (jsonify(row_dict(row)), 200) if row else error("Item not found.", 404)


@app.put("/api/items/<int:item_id>")
def update_item(item_id):
    try:
        item = validate_item(request.get_json(silent=True))
    except ValueError as exc:
        return error(str(exc))
    with get_db() as db:
        exists = db.execute("SELECT id FROM items WHERE id=?", (item_id,)).fetchone()
        if not exists:
            return error("Item not found.", 404)
        db.execute("""UPDATE items SET report_type=:report_type,item_name=:item_name,category=:category,
            colour=:colour,description=:description,location=:location,item_date=:item_date,
            contact_name=:contact_name,contact_email=:contact_email WHERE id=:id""", {**item, "id": item_id})
        row = db.execute("SELECT * FROM items WHERE id=?", (item_id,)).fetchone()
    return jsonify(row_dict(row))


@app.delete("/api/items/<int:item_id>")
def delete_item(item_id):
    with get_db() as db:
        cur = db.execute("DELETE FROM items WHERE id=?", (item_id,))
    if cur.rowcount == 0:
        return error("Item not found.", 404)
    return jsonify({"message": "Item deleted."})


def similarity(a, b):
    """Small transparent token-overlap score; replace/extend with TF-IDF for evaluation."""
    tokens_a = set(re.findall(r"[a-z0-9]+", a.lower()))
    tokens_b = set(re.findall(r"[a-z0-9]+", b.lower()))
    if not tokens_a or not tokens_b:
        return 0.0
    return len(tokens_a & tokens_b) / len(tokens_a | tokens_b)


def match_score(lost, found):
    category = 1.0 if lost["category"].lower() == found["category"].lower() else 0.0
    colour = 1.0 if lost["colour"].lower() == found["colour"].lower() else 0.0
    location = similarity(lost["location"], found["location"])
    try:
        days = abs((date.fromisoformat(lost["item_date"]) - date.fromisoformat(found["item_date"])).days)
        date_score = max(0.0, 1.0 - days / 15.0)
    except ValueError:
        date_score = 0.0
    text_score = similarity(lost["item_name"] + " " + lost["description"], found["item_name"] + " " + found["description"])
    return round(100 * (0.25*category + 0.20*colour + 0.20*location + 0.15*date_score + 0.20*text_score))


@app.get("/api/matches/<int:lost_id>")
def get_matches(lost_id):
    with get_db() as db:
        lost = db.execute("SELECT * FROM items WHERE id=? AND report_type='lost'", (lost_id,)).fetchone()
        if not lost:
            return error("Lost-item report not found.", 404)
        found_rows = db.execute("SELECT * FROM items WHERE report_type='found' AND status='open'").fetchall()
    results = []
    for found in found_rows:
        score = match_score(lost, found)
        if score > 0:
            results.append({"item": row_dict(found), "score": score})
    results.sort(key=lambda x: x["score"], reverse=True)
    return jsonify(results)


@app.get("/api/claims")
def list_claims():
    with get_db() as db:
        rows = db.execute("""SELECT c.*, i.item_name, i.report_type FROM claims c
            JOIN items i ON i.id=c.item_id ORDER BY c.created_at DESC""").fetchall()
    return jsonify([row_dict(r) for r in rows])


@app.post("/api/claims")
def create_claim():
    data = request.get_json(silent=True) or {}
    try:
        item_id = int(data.get("item_id"))
        name = clean_text(data.get("claimant_name"), "Claimant name", 100)
        email = clean_text(data.get("claimant_email"), "Claimant email", 160)
        details = clean_text(data.get("ownership_details"), "Private ownership details", 1000)
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            raise ValueError("Enter a valid claimant email address.")
    except (ValueError, TypeError) as exc:
        return error(str(exc))
    with get_db() as db:
        item = db.execute("SELECT id FROM items WHERE id=?", (item_id,)).fetchone()
        if not item:
            return error("Related item not found.", 404)
        cur = db.execute("INSERT INTO claims(item_id,claimant_name,claimant_email,ownership_details) VALUES(?,?,?,?)", (item_id,name,email,details))
        claim = db.execute("SELECT id,item_id,claimant_name,claimant_email,status,created_at FROM claims WHERE id=?", (cur.lastrowid,)).fetchone()
    return jsonify(row_dict(claim)), 201


@app.patch("/api/claims/<int:claim_id>")
def update_claim_status(claim_id):
    data = request.get_json(silent=True) or {}
    status = data.get("status")
    if status not in ("approved", "rejected", "returned"):
        return error("Status must be approved, rejected or returned.")
    with get_db() as db:
        cur = db.execute("UPDATE claims SET status=? WHERE id=?", (status, claim_id))
        if cur.rowcount == 0:
            return error("Claim not found.", 404)
        claim = db.execute("SELECT * FROM claims WHERE id=?", (claim_id,)).fetchone()
        if status == "returned":
            db.execute("UPDATE items SET status='returned' WHERE id=?", (claim["item_id"],))
    return jsonify({"id": claim_id, "status": status})


@app.delete("/api/claims/<int:claim_id>")
def delete_claim(claim_id):
    with get_db() as db:
        cur = db.execute("DELETE FROM claims WHERE id=?", (claim_id,))
    if cur.rowcount == 0:
        return error("Claim not found.", 404)
    return jsonify({"message": "Claim deleted."})


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
