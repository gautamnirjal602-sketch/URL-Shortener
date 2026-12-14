
from flask import Flask, render_template, request, jsonify, redirect
import sqlite3
import secrets
from urllib.parse import urlsplit

app = Flask(__name__)

def get_db():
    conn = sqlite3.connect("urls.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS urls (
            short_code TEXT PRIMARY KEY,
            original_url TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/shorten", methods=["POST"])
def shorten_url():
    data = request.get_json(silent=True) or {}
    original_url = data.get("url", "").strip()

    try:
        parsed = urlsplit(original_url)
        if (parsed.scheme not in ("http", "https")
                or not parsed.hostname):
            return jsonify({"error": "Enter a valid URL"}), 400
    except ValueError:
        return jsonify({"error": "Invalid URL"}), 400

    conn = get_db()

    while True:
        code = secrets.token_urlsafe(5)
        exists = conn.execute(
            "SELECT 1 FROM urls WHERE short_code = ?", (code,)
        ).fetchone()

        if not exists:
            break

    conn.execute(
        "INSERT INTO urls VALUES (?, ?)",
        (code, original_url)
    )
    conn.commit()
    conn.close()

    return jsonify({
        "short_url": request.host_url + code
    })

@app.route("/<code>")
def open_url(code):
    conn = get_db()
    result = conn.execute(
        "SELECT original_url FROM urls WHERE short_code = ?",
        (code,)
    ).fetchone()
    conn.close()

    if result is None:
        return "URL not found", 404

    return redirect(result["original_url"])

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
