from flask import Flask, request, jsonify, redirect, abort
import sqlite3
import string
import random
import os
from datetime import datetime

app = Flask(__name__)
DATABASE = "urls.db"


# ── DB helpers ────────────────────────────────────────────────────────────────

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS urls (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                original  TEXT    NOT NULL,
                short     TEXT    NOT NULL UNIQUE,
                clicks    INTEGER DEFAULT 0,
                created   TEXT    NOT NULL
            )
        """)
        conn.commit()


# ── Utilities ─────────────────────────────────────────────────────────────────

def generate_short_code(length=6):
    chars = string.ascii_letters + string.digits
    while True:
        code = "".join(random.choices(chars, k=length))
        with get_db() as conn:
            exists = conn.execute(
                "SELECT 1 FROM urls WHERE short = ?", (code,)
            ).fetchone()
        if not exists:
            return code


def is_valid_url(url: str) -> bool:
    return url.startswith("http://") or url.startswith("https://")


# ── Routes ────────────────────────────────────────────────────────────────────

@app.route("/api/shorten", methods=["POST"])
def shorten():
    """
    POST /api/shorten
    Body: { "url": "https://example.com", "custom": "mycode" (optional) }
    Returns: { "short_code": "abc123", "short_url": "http://localhost:5000/abc123" }
    """
    data = request.get_json(silent=True) or {}
    original = data.get("url", "").strip()
    custom = data.get("custom", "").strip()

    if not original:
        return jsonify({"error": "url is required"}), 400
    if not is_valid_url(original):
        return jsonify({"error": "url must start with http:// or https://"}), 400

    short = custom if custom else generate_short_code()

    # validate custom code
    if custom:
        if not custom.isalnum():
            return jsonify({"error": "Custom code must be alphanumeric"}), 400
        if len(custom) < 3 or len(custom) > 20:
            return jsonify({"error": "Custom code must be 3–20 characters"}), 400

    try:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO urls (original, short, created) VALUES (?, ?, ?)",
                (original, short, datetime.utcnow().isoformat()),
            )
            conn.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": "Short code already taken"}), 409

    base = request.host_url.rstrip("/")
    return jsonify({
        "short_code": short,
        "short_url": f"{base}/{short}",
        "original_url": original,
    }), 201


@app.route("/api/urls", methods=["GET"])
def list_urls():
    """
    GET /api/urls
    Returns all shortened URLs with click stats.
    """
    with get_db() as conn:
        rows = conn.execute(
            "SELECT original, short, clicks, created FROM urls ORDER BY created DESC"
        ).fetchall()

    return jsonify([dict(r) for r in rows]), 200


@app.route("/api/urls/<short_code>", methods=["GET"])
def get_url(short_code):
    """
    GET /api/urls/<short_code>
    Returns metadata for a single short code.
    """
    with get_db() as conn:
        row = conn.execute(
            "SELECT original, short, clicks, created FROM urls WHERE short = ?",
            (short_code,),
        ).fetchone()

    if not row:
        return jsonify({"error": "Short code not found"}), 404

    return jsonify(dict(row)), 200


@app.route("/api/urls/<short_code>", methods=["DELETE"])
def delete_url(short_code):
    """
    DELETE /api/urls/<short_code>
    Removes a short URL.
    """
    with get_db() as conn:
        result = conn.execute(
            "DELETE FROM urls WHERE short = ?", (short_code,)
        )
        conn.commit()

    if result.rowcount == 0:
        return jsonify({"error": "Short code not found"}), 404

    return jsonify({"message": f"'{short_code}' deleted successfully"}), 200


@app.route("/<short_code>")
def redirect_url(short_code):
    """
    GET /<short_code>
    Redirects to the original URL and increments the click counter.
    """
    with get_db() as conn:
        row = conn.execute(
            "SELECT original FROM urls WHERE short = ?", (short_code,)
        ).fetchone()

        if not row:
            abort(404)

        conn.execute(
            "UPDATE urls SET clicks = clicks + 1 WHERE short = ?", (short_code,)
        )
        conn.commit()

    return redirect(row["original"], code=302)


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
