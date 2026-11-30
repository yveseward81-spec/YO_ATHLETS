# database/db.py
import sqlite3
import os

DB_PATH = "yo_athlets.db"

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db_v1(db_path=None):
    global DB_PATH
    if db_path:
        DB_PATH = db_path

    conn = get_connection()
    cur = conn.cursor()
    
    # 1. Table athletes avec xp et level
    cur.execute("""
    CREATE TABLE IF NOT EXISTS athletes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL,
        password TEXT DEFAULT '',
        name TEXT DEFAULT 'Pratiquant',
        xp INTEGER DEFAULT 0,
        level INTEGER DEFAULT 1,
        total_sessions INTEGER DEFAULT 0,
        current_cycle_id TEXT DEFAULT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # 2. Table assigned_cycles requise
    cur.execute("""
    CREATE TABLE IF NOT EXISTS assigned_cycles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        athlete_email TEXT NOT NULL,
        cycle_id TEXT NOT NULL,
        cycle_name TEXT DEFAULT 'Cycle Premium',
        assigned_by TEXT DEFAULT 'coach@YOATHLETS.com',
        assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        status TEXT DEFAULT 'active'
    )
    """)

    # 3. Table completed_sessions pour le suivi des XP (+50)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS completed_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        athlete_email TEXT NOT NULL,
        cycle_id TEXT NOT NULL,
        xp_gained INTEGER DEFAULT 50,
        completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    conn.commit()

    # Migration PRAGMA table_info pour s'assurer que les colonnes existent
    cur.execute("PRAGMA table_info(athletes)")
    cols = [row[1] for row in cur.fetchall()]
    if 'xp' not in cols:
        cur.execute("ALTER TABLE athletes ADD COLUMN xp INTEGER DEFAULT 0")
    if 'level' not in cols:
        cur.execute("ALTER TABLE athletes ADD COLUMN level INTEGER DEFAULT 1")
    if 'total_sessions' not in cols:
        cur.execute("ALTER TABLE athletes ADD COLUMN total_sessions INTEGER DEFAULT 0")
        
    conn.commit()
    conn.close()

# Alias de compatibilité
init_db = init_db_v1
```[cite: 11]

---

### 2. `app/models/athlete_model.py`
```python
# app/models/athlete_model.py
import sqlite3
import os

DB_PATH = "yo_athlets.db"
for p in ["app/database/yo_athlets.db", "database/yo_athlets.db", "yo_athlets.db"]:
    if os.path.exists(p):
        DB_PATH = p
        break

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db_v1(db_path=None):
    global DB_PATH
    if db_path:
        DB_PATH = db_path
        
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS athletes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL,
        password TEXT DEFAULT '',
        name TEXT DEFAULT 'Pratiquant',
        xp INTEGER DEFAULT 0,
        level INTEGER DEFAULT 1,
        total_sessions INTEGER DEFAULT 0,
        current_cycle_id TEXT DEFAULT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS assigned_cycles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        athlete_email TEXT NOT NULL,
        cycle_id TEXT NOT NULL,
        cycle_name TEXT DEFAULT 'Cycle Premium',
        assigned_by TEXT DEFAULT 'coach@YOATHLETS.com',
        assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        status TEXT DEFAULT 'active'
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS completed_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        athlete_email TEXT NOT NULL,
        cycle_id TEXT NOT NULL,
        xp_gained INTEGER DEFAULT 50,
        completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    conn.commit()

    cur.execute("PRAGMA table_info(athletes)")
    cols = [row[1] for row in cur.fetchall()]
    if 'xp' not in cols:
        cur.execute("ALTER TABLE athletes ADD COLUMN xp INTEGER DEFAULT 0")
    if 'level' not in cols:
        cur.execute("ALTER TABLE athletes ADD COLUMN level INTEGER DEFAULT 1")
    if 'total_sessions' not in cols:
        cur.execute("ALTER TABLE athletes ADD COLUMN total_sessions INTEGER DEFAULT 0")
    conn.commit()
    conn.close()

def get_active_cycle(athlete_email):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM assigned_cycles WHERE athlete_email = ? AND status = 'active' ORDER BY id DESC LIMIT 1", (athlete_email,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None

def complete_session(athlete_email, cycle_id):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("UPDATE athletes SET xp = xp + 50, total_sessions = total_sessions + 1 WHERE email = ?", (athlete_email,))
        cur.execute("INSERT INTO completed_sessions (athlete_email, cycle_id) VALUES (?, ?)", (athlete_email, cycle_id))
        cur.execute("SELECT xp FROM athletes WHERE email = ?", (athlete_email,))
        row = cur.fetchone()
        xp = row[0] if row else 50
        conn.commit()
        conn.close()
        return {"success": True, "xp": xp}
    except Exception as e:
        conn.rollback()
        conn.close()
        return {"success": False, "error": str(e)}
```[cite: 11]

---

### 3. `main.py`
```python
# main.py
import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtWidgets import QApplication
from app.ui.theme import Theme

# Initialisation rigoureuse de la base de données V1 avec double fallback
db_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "database")
os.makedirs(db_dir, exist_ok=True)
db_path = os.path.join(db_dir, "yo_athlets.db")

try:
    from app.models.athlete_model import init_db_v1
    init_db_v1(db_path)
except Exception:
    try:
        from database.db import init_db_v1
        init_db_v1(db_path)
    except Exception as e:
        print(f"[Init DB Error] {e}")

from app.ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    Theme.apply(app)
    
    main_window = MainWindow(db_path=db_path)
    main_window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()