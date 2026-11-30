# app/database/connection.py
import sqlite3
import os


class DatabaseManager:
    """Gestionnaire centralisé pour la base de données SQLite d'YO ATHLETS."""

    def __init__(self, db_path: str = None):
        if not db_path:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            db_path = os.path.join(base_dir, "database", "YO ATHLETS.db")
        
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self.init_db()

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        """Initialisation et mise à jour des tables."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Table Exercices
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS exercises (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL DEFAULT '',
                    target TEXT,
                    media_url TEXT,
                    status TEXT,
                    description TEXT
                )
            """)

            # Migration dynamique de la table exercices si déjà créés sous l'ancien schéma
            cursor.execute("PRAGMA table_info(exercises);")
            ex_columns = [column[1] for column in cursor.fetchall()]
            for col, col_type in [("title", "TEXT NOT NULL DEFAULT ''"), ("target", "TEXT"), ("media_url", "TEXT"), ("status", "TEXT"), ("description", "TEXT")]:
                if col not in ex_columns:
                    cursor.execute(f"ALTER TABLE exercises ADD COLUMN {col} {col_type};")

            # Table Athlètes
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS athletes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    first_name TEXT NOT NULL,
                    last_name TEXT NOT NULL,
                    sport TEXT,
                    level TEXT,
                    status TEXT DEFAULT 'Active',
                    xp_points INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Table Séances / Sessions
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    athlete_id INTEGER,
                    athlete_name TEXT NOT NULL,
                    session_date TEXT NOT NULL,
                    duration TEXT,
                    intensity TEXT,
                    status TEXT DEFAULT 'Scheduled'
                )
            """)

            # Migration de la table sessions
            cursor.execute("PRAGMA table_info(sessions);")
            s_columns = [column[1] for column in cursor.fetchall()]
            if "athlete_id" not in s_columns:
                cursor.execute("ALTER TABLE sessions ADD COLUMN athlete_id INTEGER;")

            conn.commit()

    def fetch_all(self, query: str, params: tuple = ()):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return cursor.fetchall()

    def execute_query(self, query: str, params: tuple = ()):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            conn.commit()
            return cursor.lastrowid