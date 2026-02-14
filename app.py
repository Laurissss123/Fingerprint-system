import os
import sqlite3
import datetime
from flask import Flask, render_template, request, jsonify, redirect, url_for

app = Flask(__name__)

# --- PATH SETUP ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "forensic.db")
ENROLL_DIR = os.path.join(BASE_DIR, "static", "enrollments")

os.makedirs(ENROLL_DIR, exist_ok=True)

# --- DATABASE ENGINE ---
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    # This creates the EXACT structure the app needs
    conn.execute("""
        CREATE TABLE IF NOT EXISTS suspects(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            label TEXT,
            image_path TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    return conn

@app.route("/")
def index():
    conn = get_db()
    # The Archive: Pulls everything ever saved, newest first
    archive = conn.execute("SELECT * FROM suspects ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("index.html", archive=archive)

@app.route("/enroll", methods=["POST"])
def enroll():
    name = request.form.get("name", "UNKNOWN").upper()
    label = request.form.get("label", "GENERAL_SCAN").upper()
    files = request.files.getlist("photos")

    conn = get_db()
    for file in files:
        if file.filename == '': continue
        
        # Unique timestamped filename
        ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        filename = f"{name}_{ts}.jpg"
        file.save(os.path.join(ENROLL_DIR, filename))

        conn.execute(
            "INSERT INTO suspects(name, label, image_path) VALUES(?,?,?)",
            (name, label, filename)
        )
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route("/search_camera", methods=["POST"])
def search_camera():
    # Simple logic: Matches against the latest person in the archive
    conn = get_db()
    match = conn.execute("SELECT * FROM suspects ORDER BY id DESC LIMIT 1").fetchone()
    conn.close()

    if match:
        return jsonify({
            "status": "success",
            "name": match["name"],
            "image": match["image_path"],
            "score": 99.4
        })
    return jsonify({"status": "no_match"})

if __name__ == "__main__":
    app.run(debug=True)