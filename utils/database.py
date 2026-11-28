import sqlite3
from config import DATABASE_PATH, DATABASE_DIR

def _connect():
    DATABASE_DIR.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection

def init_db():
    with _connect() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                prediction TEXT NOT NULL,
                confidence REAL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

def add_prediction(filename, prediction, confidence, status, created_at):
    with _connect() as con:
        con.execute(
            "INSERT INTO predictions(filename,prediction,confidence,status,created_at) VALUES(?,?,?,?,?)",
            (filename, prediction, confidence, status, created_at)
        )

def get_recent_predictions(limit=100):
    with _connect() as con:
        rows = con.execute(
            "SELECT * FROM predictions ORDER BY id DESC LIMIT ?", (int(limit),)
        ).fetchall()
        return [dict(row) for row in rows]

def get_prediction_summary():
    with _connect() as con:
        row = con.execute("""
            SELECT COUNT(*) AS total,
                   SUM(CASE WHEN status = 'classified' THEN 1 ELSE 0 END) AS classified,
                   SUM(CASE WHEN status != 'classified' THEN 1 ELSE 0 END) AS unsupported,
                   AVG(CASE WHEN status = 'classified' THEN confidence END) AS average_confidence
            FROM predictions
        """).fetchone()
        return {"total": row["total"] or 0, "classified": row["classified"] or 0,
                "unsupported": row["unsupported"] or 0,
                "average_confidence": round(row["average_confidence"], 2)
                if row["average_confidence"] is not None else None}
