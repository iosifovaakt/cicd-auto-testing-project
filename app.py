from flask import Flask, render_template, request, redirect, url_for, jsonify
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from pathlib import Path
import sqlite3
import time


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "tasks.db"


REQUEST_COUNT = Counter(
    "flask_http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"]
)

REQUEST_LATENCY = Histogram(
    "flask_http_request_duration_seconds",
    "HTTP request duration",
    ["endpoint"]
)


def get_db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    connection = get_db()

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            done INTEGER NOT NULL DEFAULT 0,
            priority TEXT NOT NULL DEFAULT 'Medium',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    columns = [
        row["name"]
        for row in connection.execute("PRAGMA table_info(tasks)").fetchall()
    ]

    if "priority" not in columns:
        connection.execute(
            "ALTER TABLE tasks ADD COLUMN priority TEXT NOT NULL DEFAULT 'Medium'"
        )

    if "created_at" not in columns:
        connection.execute(
            "ALTER TABLE tasks ADD COLUMN created_at DATETIME"
        )

        connection.execute(
            """
            UPDATE tasks
            SET created_at = CURRENT_TIMESTAMP
            WHERE created_at IS NULL
            """
        )

    connection.commit()
    connection.close()


def create_app(test_config=None):
    app = Flask(__name__)

    if test_config:
        app.config.update(test_config)

    @app.before_request
    def start_timer():
        request._start_time = time.time()

    @app.after_request
    def record_metrics(response):
        endpoint = request.path

        REQUEST_COUNT.labels(
            request.method,
            endpoint,
            str(response.status_code)
        ).inc()

        if hasattr(request, "_start_time"):
            REQUEST_LATENCY.labels(endpoint).observe(
                time.time() - request._start_time
            )

        return response

    @app.get("/")
    def index():
        search = request.args.get("q", "").strip()
        status = request.args.get("status", "all")
        priority = request.args.get("priority", "all")

        connection = get_db()

        query = "SELECT * FROM tasks WHERE 1=1"
        parameters = []

        if search:
            query += " AND title LIKE ?"
            parameters.append(f"%{search}%")

        if status == "pending":
            query += " AND done = 0"
        elif status == "done":
            query += " AND done = 1"

        if priority in {"Low", "Medium", "High"}:
            query += " AND priority = ?"
            parameters.append(priority)

        query += """
            ORDER BY
                CASE priority
                    WHEN 'High' THEN 1
                    WHEN 'Medium' THEN 2
                    WHEN 'Low' THEN 3
                    ELSE 4
                END,
                id DESC
        """

        tasks = connection.execute(
            query,
            parameters
        ).fetchall()

        total = connection.execute(
            "SELECT COUNT(*) FROM tasks"
        ).fetchone()[0]

        pending = connection.execute(
            "SELECT COUNT(*) FROM tasks WHERE done = 0"
        ).fetchone()[0]

        completed = connection.execute(
            "SELECT COUNT(*) FROM tasks WHERE done = 1"
        ).fetchone()[0]

        high_priority = connection.execute(
            """
            SELECT COUNT(*)
            FROM tasks
            WHERE priority = 'High'
            AND done = 0
            """
        ).fetchone()[0]

        connection.close()

        return render_template(
            "index.html",
            tasks=tasks,
            total=total,
            pending=pending,
            completed=completed,
            high_priority=high_priority,
            search=search,
            status=status,
            selected_priority=priority
        )

    @app.post("/tasks")
    def add_task():
        title = request.form.get("title", "").strip()
        priority = request.form.get("priority", "Medium")

        if not title:
            return jsonify({
                "error": "Task title is required"
            }), 400

        if priority not in {"Low", "Medium", "High"}:
            priority = "Medium"

        connection = get_db()

        connection.execute(
            """
            INSERT INTO tasks (
                title,
                priority,
                done,
                created_at
            )
            VALUES (?, ?, 0, CURRENT_TIMESTAMP)
            """,
            (title, priority)
        )

        connection.commit()
        connection.close()

        return redirect(url_for("index"))

    @app.post("/tasks/<int:task_id>/toggle")
    def toggle_task(task_id):
        connection = get_db()

        task = connection.execute(
            "SELECT * FROM tasks WHERE id = ?",
            (task_id,)
        ).fetchone()

        if task is None:
            connection.close()

            return jsonify({
                "error": "Task not found"
            }), 404

        new_status = 0 if task["done"] else 1

        connection.execute(
            """
            UPDATE tasks
            SET done = ?
            WHERE id = ?
            """,
            (new_status, task_id)
        )

        connection.commit()
        connection.close()

        return redirect(url_for("index"))

    @app.post("/tasks/<int:task_id>/delete")
    def delete_task(task_id):
        connection = get_db()

        task = connection.execute(
            "SELECT * FROM tasks WHERE id = ?",
            (task_id,)
        ).fetchone()

        if task is None:
            connection.close()

            return jsonify({
                "error": "Task not found"
            }), 404

        connection.execute(
            "DELETE FROM tasks WHERE id = ?",
            (task_id,)
        )

        connection.commit()
        connection.close()

        return redirect(url_for("index"))

    @app.get("/health")
    def health():
        return jsonify({
            "service": "task-manager",
            "status": "ok"
        })

    @app.get("/metrics")
    def metrics():
        return (
            generate_latest(),
            200,
            {
                "Content-Type": CONTENT_TYPE_LATEST
            }
        )

    return app


app = create_app()


if __name__ == "__main__":
    init_db()

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )
