from flask import Flask, render_template, request, redirect, url_for, jsonify
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "tasks.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending'
        )
    ''')
    conn.commit()
    conn.close()

def create_app(test_config=None):
    app = Flask(__name__)
    if test_config:
        app.config.update(test_config)

    @app.get("/")
    def index():
        conn = get_db()
        tasks = conn.execute("SELECT * FROM tasks ORDER BY id DESC").fetchall()
        conn.close()
        return render_template("index.html", tasks=tasks)

    @app.post("/tasks")
    def add_task():
        title = request.form.get("title", "").strip()
        if not title:
            return "Task title is required", 400
        conn = get_db()
        conn.execute("INSERT INTO tasks(title) VALUES (?)", (title,))
        conn.commit()
        conn.close()
        return redirect(url_for("index"))

    @app.post("/tasks/<int:task_id>/toggle")
    def toggle_task(task_id):
        conn = get_db()
        task = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if task is None:
            conn.close()
            return "Task not found", 404
        new_status = "Done" if task["status"] != "Done" else "Pending"
        conn.execute("UPDATE tasks SET status = ? WHERE id = ?", (new_status, task_id))
        conn.commit()
        conn.close()
        return redirect(url_for("index"))

    @app.post("/tasks/<int:task_id>/delete")
    def delete_task(task_id):
        conn = get_db()
        conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        conn.commit()
        conn.close()
        return redirect(url_for("index"))

    @app.get("/health")
    def health():
        return jsonify(status="ok", service="task-manager"), 200

    return app

app = create_app()

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000)
