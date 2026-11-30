# app/core/database.py
import csv
from datetime import datetime, timedelta
import random
import sqlite3
import time
import uuid
import os
import shutil

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "database", "yo_athlets.db")
STORAGE_MEDIA_DIR = os.path.join(BASE_DIR, "storage", "media")
STORAGE_VIDEOS_DIR = os.path.join(STORAGE_MEDIA_DIR, "videos")
STORAGE_IMAGES_DIR = os.path.join(STORAGE_MEDIA_DIR, "images")

if not os.path.exists(os.path.dirname(DEFAULT_DB_PATH)):
    os.makedirs(os.path.dirname(DEFAULT_DB_PATH), exist_ok=True)
    if os.path.exists("yo_athlets.db"):
        shutil.copy("yo_athlets.db", DEFAULT_DB_PATH)


def ensure_media_storage() -> dict:
    """Garantit l'existence de l'arborescence physique normalisée storage/media/{videos,images}."""
    os.makedirs(STORAGE_VIDEOS_DIR, exist_ok=True)
    os.makedirs(STORAGE_IMAGES_DIR, exist_ok=True)
    return {
        "root": STORAGE_MEDIA_DIR,
        "videos": STORAGE_VIDEOS_DIR,
        "images": STORAGE_IMAGES_DIR,
    }


def get_connection(db_path: str = DEFAULT_DB_PATH):
    """Ouvre et retourne une connexion SQLite active avec row_factory activé."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str = DEFAULT_DB_PATH):
    """Initialise les dossiers physiques, toutes les tables requises et applique les migrations défensives."""
    ensure_media_storage()

    if db_path and os.path.dirname(db_path):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)

    conn = get_connection(db_path)
    cursor = conn.cursor()

    # Table des utilisateurs
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'athlete',
            is_active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Table des athlètes / pratiquants
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS athletes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            sport TEXT,
            gender TEXT DEFAULT 'Homme',
            level TEXT DEFAULT 'Bronze',
            xp_points INTEGER DEFAULT 0,
            avatar_path TEXT,
            birth_date TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Table des séances
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            athlete_id INTEGER,
            athlete_name TEXT,
            session_date DATETIME,
            duration INTEGER,
            status TEXT DEFAULT 'Planifiée',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (athlete_id) REFERENCES athletes (id) ON DELETE SET NULL
        )
    """)

    # Table du journal d'auditing
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT,
            description TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Table des exercices & médias persistants
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS exercices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titre TEXT NOT NULL,
            description TEXT,
            categorie TEXT,
            video_url TEXT,
            file_path TEXT,
            media_type TEXT DEFAULT 'video',
            ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS exercises (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            target TEXT,
            description TEXT,
            status TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Table des captures biométriques (Avatar 3D)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS biomechanical_captures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            athlete_id INTEGER,
            posture_type TEXT,
            knee_angle REAL,
            pelvis_stability REAL,
            push_symmetry REAL,
            joints_json TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (athlete_id) REFERENCES athletes (id) ON DELETE CASCADE
        )
    """)

    # Table des mesures morphologiques
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS morphological_measures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            athlete_id INTEGER,
            chest REAL,
            waist REAL,
            arm REAL,
            thigh REAL,
            weight REAL,
            recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (athlete_id) REFERENCES athletes (id) ON DELETE CASCADE
        )
    """)

    # Table des invitations
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS athlete_invitations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            athlete_name TEXT NOT NULL,
            email TEXT NOT NULL,
            token TEXT UNIQUE NOT NULL,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at TIMESTAMP NOT NULL
        )
    """)

    # Table des codes temporaires (Magic Codes)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS magic_codes (
            email TEXT PRIMARY KEY,
            code TEXT NOT NULL,
            expires_at INTEGER NOT NULL
        )
    """)

    # Migrations défensives automatiques (sans défaut non-constant pour compatibilité SQLite ALTER TABLE)
    migrations = [
        ("athletes", "avatar_path", "TEXT"),
        ("athletes", "gender", "TEXT"),
        ("athletes", "level", "TEXT"),
        ("athletes", "birth_date", "TEXT"),
        ("athletes", "notes", "TEXT"),
        ("athletes", "email", "TEXT"),
        ("athletes", "phone", "TEXT"),
        ("athletes", "sport", "TEXT"),
        ("athletes", "xp_points", "INTEGER"),
        ("exercices", "file_path", "TEXT"),
        ("exercices", "media_type", "TEXT DEFAULT 'video'"),
        ("exercices", "ingested_at", "TIMESTAMP"),
    ]
    for table, col, col_type in migrations:
        try:
            cursor.execute(f"ALTER TABLE {table} ADD COLUMN {col} {col_type};")
        except sqlite3.OperationalError:
            pass

    # Backfill des lignes existantes sans ingested_at ou file_path
    cursor.execute("""
        UPDATE exercices
        SET ingested_at = COALESCE(ingested_at, created_at, CURRENT_TIMESTAMP)
        WHERE ingested_at IS NULL;
    """)
    cursor.execute("""
        UPDATE exercices
        SET file_path = video_url
        WHERE (file_path IS NULL OR file_path = '') AND video_url IS NOT NULL AND video_url != '';
    """)

    # Seeding des comptes utilisateurs par défaut
    comptes_defaut = [
        ('admin@YO ATHLETS.com', 'Administrateur YO ATHLETS', 'admin123', 'admin'),
        ('athlete@YO ATHLETS.com', 'Athlète Test', 'athlete123', 'athlete')
    ]

    for email, full_name, pwd, role in comptes_defaut:
        cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
        if not cursor.fetchone():
            cursor.execute(
                "INSERT INTO users (email, full_name, password_hash, role) VALUES (?, ?, ?, ?)",
                (email, full_name, pwd, role)
            )

    conn.commit()
    conn.close()


# --- CRUD ATHLÈTES ---

def get_all_athletes(db_path: str = DEFAULT_DB_PATH) -> list:
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, first_name, last_name, email, phone, sport, gender, level, xp_points, avatar_path, birth_date, notes, created_at 
        FROM athletes 
        ORDER BY last_name, first_name;
    """)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_athlete_by_id(athlete_id: int, db_path: str = DEFAULT_DB_PATH) -> dict:
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, first_name, last_name, email, phone, sport, gender, level, xp_points, avatar_path, birth_date, notes, created_at 
        FROM athletes 
        WHERE id = ?;
    """, (athlete_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else {}


def add_athlete(first_name: str, last_name: str, email: str = "", phone: str = "", sport: str = "", gender: str = "Homme", level: str = "Bronze", avatar_path: str = "", birth_date: str = "", notes: str = "", db_path: str = DEFAULT_DB_PATH) -> bool:
    try:
        conn = get_connection(db_path)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO athletes (first_name, last_name, email, phone, sport, gender, level, xp_points, avatar_path, birth_date, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?);
        """, (first_name.strip(), last_name.strip(), email.strip(), phone.strip(), sport.strip(), gender.strip(), level.strip(), avatar_path.strip(), birth_date.strip(), notes.strip()))
        cursor.execute("INSERT INTO audit_logs (event_type, description) VALUES (?, ?);", ("ATHLETE_ADD", f"Athlète {first_name} {last_name} ajouté"))
        conn.commit()
        conn.close()
        return True
    except sqlite3.Error as e:
        print(f"❌ Erreur ajout athlète : {e}")
        return False


def update_athlete(athlete_id: int, first_name: str, last_name: str, email: str, phone: str, sport: str, gender: str = "Homme", level: str = "Bronze", avatar_path: str = "", birth_date: str = "", notes: str = "", db_path: str = DEFAULT_DB_PATH) -> bool:
    try:
        conn = get_connection(db_path)
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE athletes 
            SET first_name = ?, last_name = ?, email = ?, phone = ?, sport = ?, gender = ?, level = ?, avatar_path = ?, birth_date = ?, notes = ?
            WHERE id = ?;
        """, (first_name.strip(), last_name.strip(), email.strip(), phone.strip(), sport.strip(), gender.strip(), level.strip(), avatar_path.strip(), birth_date.strip(), notes.strip(), athlete_id))
        cursor.execute("INSERT INTO audit_logs (event_type, description) VALUES (?, ?);", ("ATHLETE_UPDATE", f"Athlète #{athlete_id} mis à jour"))
        conn.commit()
        conn.close()
        return True
    except sqlite3.Error as e:
        print(f"❌ Erreur mise à jour athlète : {e}")
        return False


def delete_athlete(athlete_id: int, db_path: str = DEFAULT_DB_PATH) -> bool:
    try:
        conn = get_connection(db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM athletes WHERE id = ?;", (athlete_id,))
        cursor.execute("INSERT INTO audit_logs (event_type, description) VALUES (?, ?);", ("ATHLETE_DELETE", f"Athlète #{athlete_id} supprimé"))
        conn.commit()
        conn.close()
        return True
    except sqlite3.Error as e:
        print(f"❌ Erreur suppression athlète : {e}")
        return False


# --- CAPTURES ET MORPHOLOGIE ---

def get_athlete_captures(athlete_id: int, db_path: str = DEFAULT_DB_PATH) -> list:
    if not athlete_id:
        return []
    try:
        conn = get_connection(db_path)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, athlete_id, posture_type, knee_angle, pelvis_stability, push_symmetry, joints_json, created_at 
            FROM biomechanical_captures WHERE athlete_id = ? ORDER BY created_at DESC;
        """, (athlete_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]
    except sqlite3.Error:
        return []


def get_athlete_morpho_history(athlete_id: int, db_path: str = DEFAULT_DB_PATH) -> list:
    """Récupère l'historique des mesures morphologiques pour un athlète."""
    if not athlete_id:
        return []
    try:
        conn = get_connection(db_path)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, athlete_id, chest, waist, arm, thigh, weight, recorded_at 
            FROM morphological_measures WHERE athlete_id = ? ORDER BY recorded_at DESC;
        """, (athlete_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]
    except sqlite3.Error:
        return []


# --- CRUD SÉANCES (SESSIONS) ---

def get_all_sessions(db_path: str = DEFAULT_DB_PATH) -> list:
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT s.id as id, s.title, s.athlete_id, COALESCE(s.athlete_name, a.first_name || ' ' || a.last_name, '-') as athlete_display,
               s.session_date, s.duration, s.status, s.created_at
        FROM sessions s
        LEFT JOIN athletes a ON s.athlete_id = a.id
        ORDER BY s.session_date DESC;
    """)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_session(title: str, athlete_id: int, session_date: str, duration: int, status: str = "Planifiée", athlete_name: str = None, db_path: str = DEFAULT_DB_PATH) -> bool:
    try:
        conn = get_connection(db_path)
        cursor = conn.cursor()
        if not athlete_name and athlete_id:
            cursor.execute("SELECT first_name, last_name FROM athletes WHERE id = ?;", (athlete_id,))
            ath = cursor.fetchone()
            athlete_name = f"{ath[0]} {ath[1]}" if ath else "Inconnu"

        cursor.execute("""
            INSERT INTO sessions (title, athlete_id, athlete_name, session_date, duration, status) 
            VALUES (?, ?, ?, ?, ?, ?);
        """, (title.strip(), athlete_id, athlete_name, session_date, duration, status))
        cursor.execute("INSERT INTO audit_logs (event_type, description) VALUES (?, ?);", ("SESSION_ADD", f"Séance '{title}' planifiée"))
        conn.commit()
        conn.close()
        return True
    except sqlite3.Error as e:
        print(f"❌ Erreur ajout séance : {e}")
        return False


def update_session(session_id: int, title: str, athlete_id: int, session_date: str, duration: int, status: str, athlete_name: str = None, db_path: str = DEFAULT_DB_PATH) -> bool:
    try:
        conn = get_connection(db_path)
        cursor = conn.cursor()
        if not athlete_name and athlete_id:
            cursor.execute("SELECT first_name, last_name FROM athletes WHERE id = ?;", (athlete_id,))
            ath = cursor.fetchone()
            athlete_name = f"{ath[0]} {ath[1]}" if ath else "Inconnu"

        cursor.execute("""
            UPDATE sessions 
            SET title = ?, athlete_id = ?, athlete_name = ?, session_date = ?, duration = ?, status = ? 
            WHERE id = ?;
        """, (title.strip(), athlete_id, athlete_name, session_date, duration, status, session_id))
        cursor.execute("INSERT INTO audit_logs (event_type, description) VALUES (?, ?);", ("SESSION_UPDATE", f"Séance #{session_id} modifiée"))
        conn.commit()
        conn.close()
        return True
    except sqlite3.Error as e:
        print(f"❌ Erreur mise à jour séance : {e}")
        return False


def delete_session(session_id: int, db_path: str = DEFAULT_DB_PATH) -> bool:
    try:
        conn = get_connection(db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM sessions WHERE id = ?;", (session_id,))
        cursor.execute("INSERT INTO audit_logs (event_type, description) VALUES (?, ?);", ("SESSION_DELETE", f"Séance #{session_id} supprimée"))
        conn.commit()
        conn.close()
        return True
    except sqlite3.Error as e:
        print(f"❌ Erreur suppression séance : {e}")
        return False


def update_session_status(session_id: int, new_status: str, db_path: str = DEFAULT_DB_PATH) -> bool:
    try:
        conn = get_connection(db_path)
        cursor = conn.cursor()
        cursor.execute("UPDATE sessions SET status = ? WHERE id = ?;", (new_status, session_id))
        conn.commit()
        conn.close()
        return True
    except sqlite3.Error as e:
        print(f"❌ Erreur statut séance : {e}")
        return False


# --- EXERCICES & MÉDIAS PERSISTANTS (CRUD) ---

def add_exercise_media(
    titre: str,
    categorie: str,
    file_path: str,
    media_type: str = "video",
    description: str = "",
    db_path: str = DEFAULT_DB_PATH,
) -> int:
    """Enregistre un exercice/média persisté dans la table exercices et retourne son ID."""
    try:
        conn = get_connection(db_path)
        cursor = conn.cursor()
        normalized_rel_path = file_path.replace("\\", "/")
        now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cursor.execute("""
            INSERT INTO exercices (titre, description, categorie, video_url, file_path, media_type, ingested_at)
            VALUES (?, ?, ?, ?, ?, ?, ?);
        """, (
            titre.strip(),
            description.strip(),
            categorie.strip(),
            normalized_rel_path,
            normalized_rel_path,
            media_type.strip().lower(),
            now_iso,
        ))
        new_id = cursor.lastrowid
        cursor.execute(
            "INSERT INTO audit_logs (event_type, description) VALUES (?, ?);",
            ("MEDIA_IMPORT", f"Média '{titre.strip()}' ({media_type}) importé"),
        )
        conn.commit()
        conn.close()
        return new_id
    except sqlite3.Error as e:
        print(f"❌ Erreur ajout exercice/média : {e}")
        return -1


def get_all_exercices(media_type: str = None, db_path: str = DEFAULT_DB_PATH) -> list:
    """Récupère tous les exercices et médias persistés (avec résolution du chemin absolu)."""
    try:
        conn = get_connection(db_path)
        cursor = conn.cursor()
        if media_type:
            cursor.execute("""
                SELECT id, titre, description, categorie, video_url, file_path, media_type, ingested_at, created_at
                FROM exercices
                WHERE media_type = ?
                ORDER BY id DESC;
            """, (media_type,))
        else:
            cursor.execute("""
                SELECT id, titre, description, categorie, video_url, file_path, media_type, ingested_at, created_at
                FROM exercices
                ORDER BY id DESC;
            """)
        rows = cursor.fetchall()
        conn.close()

        results = []
        for r in rows:
            item = dict(r)
            rel_path = item.get("file_path") or item.get("video_url") or ""
            if rel_path and not os.path.isabs(rel_path):
                item["abs_path"] = os.path.normpath(os.path.join(BASE_DIR, rel_path))
            else:
                item["abs_path"] = rel_path
            results.append(item)
        return results
    except sqlite3.Error as e:
        print(f"❌ Erreur lecture exercices/médias : {e}")
        return []


def delete_exercise(exercise_id: int, delete_physical_file: bool = True, db_path: str = DEFAULT_DB_PATH) -> bool:
    """Supprime proprement un exercice/média par ID en base et nettoie le fichier physique associé dans storage/."""
    try:
        conn = get_connection(db_path)
        cursor = conn.cursor()

        # Récupération du chemin physique avant suppression
        if delete_physical_file:
            cursor.execute("SELECT file_path, video_url FROM exercices WHERE id = ?;", (exercise_id,))
            row = cursor.fetchone()
            if row:
                rel_path = row["file_path"] or row["video_url"]
                if rel_path:
                    abs_path = rel_path if os.path.isabs(rel_path) else os.path.normpath(os.path.join(BASE_DIR, rel_path))
                    if os.path.exists(abs_path) and os.path.commonpath([BASE_DIR, abs_path]) == BASE_DIR:
                        try:
                            os.remove(abs_path)
                        except OSError as file_err:
                            print(f"⚠️ Impossible de supprimer le fichier physique {abs_path} : {file_err}")

        for table in ("exercices", "exercises"):
            cursor.execute(f"DELETE FROM {table} WHERE id = ?;", (exercise_id,))

        cursor.execute(
            "INSERT INTO audit_logs (event_type, description) VALUES (?, ?);",
            ("MEDIA_DELETE", f"Exercice/Média #{exercise_id} supprimé"),
        )
        conn.commit()
        conn.close()
        return True
    except sqlite3.Error as e:
        print(f"❌ Erreur suppression exercice : {e}")
        return False


# --- INVITATIONS ET AUTHENTIFICATION ---

def save_invitation(athlete_name: str, email: str, token: str = None, expiry_days: int = 7, db_path: str = DEFAULT_DB_PATH) -> bool:
    expires_at = datetime.now() + timedelta(days=expiry_days)
    if not token:
        token = str(uuid.uuid4())
    try:
        conn = get_connection(db_path)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO athlete_invitations (athlete_name, email, token, expires_at) VALUES (?, ?, ?, ?)",
            (athlete_name, email, token, expires_at.isoformat()),
        )
        conn.commit()
        conn.close()
        return True
    except sqlite3.Error:
        return False


def validate_token(token: str, db_path: str = DEFAULT_DB_PATH) -> dict:
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT athlete_name, email, status, expires_at FROM athlete_invitations WHERE token = ?", (token,))
    row = cursor.fetchone()
    conn.close()

    if not row:
        return {"valid": False, "reason": "Jeton introuvable ou invalide."}
    name, email, status, expires_at_str = row
    if status == "used":
        return {"valid": False, "reason": "Ce lien d'invitation a déjà été utilisé."}
    if datetime.now() > datetime.fromisoformat(expires_at_str):
        return {"valid": False, "reason": "Ce lien d'invitation a expiré."}
    return {"valid": True, "name": name, "email": email}