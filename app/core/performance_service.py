# -*- coding: utf-8 -*-
"""Persistance des résultats réellement effectués pendant une séance."""

from app.core.database import DEFAULT_DB_PATH
import sqlite3


def get_session_performances(session_id: int, db_path: str = DEFAULT_DB_PATH):
    """Retourne les exercices prescrits et leur dernier résultat saisi."""
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row

    try:
        return connection.execute(
            """
            SELECT
                se.id AS session_exercise_id,
                se.exercise_id,
                se.exercise_order,
                se.sets AS planned_sets,
                se.repetitions AS planned_repetitions,
                e.titre AS exercise_name,
                ps.id AS performance_id,
                ps.sets,
                ps.repetitions,
                ps.load,
                ps.load_unit,
                ps.rpe,
                ps.notes
            FROM session_exercises se
            INNER JOIN exercices e ON e.id = se.exercise_id
            LEFT JOIN performance_stats ps
                ON ps.id = (
                    SELECT latest.id
                    FROM performance_stats latest
                    WHERE latest.session_id = se.session_id
                      AND latest.exercise_id = se.exercise_id
                      AND latest.stat_type = 'exercise'
                    ORDER BY latest.recorded_at DESC, latest.id DESC
                    LIMIT 1
                )
            WHERE se.session_id = ?
            ORDER BY se.exercise_order ASC, se.id ASC
            """,
            (session_id,),
        ).fetchall()
    finally:
        connection.close()


def save_session_performances(session_id: int, athlete_id: int, rows: list, recorded_at: str, db_path: str = DEFAULT_DB_PATH):
    """Crée ou met à jour les résultats réels d'une séance[cite: 23]."""
    connection = sqlite3.connect(db_path)

    try:
        for row in rows:
            if row.get("performance_id") is None:
                connection.execute(
                    """
                    INSERT INTO performance_stats (
                        athlete_id, session_id, exercise_id,
                        stat_type, stat_name, value, unit,
                        sets, repetitions, load, load_unit, rpe, notes,
                        recorded_at
                    ) VALUES (?, ?, ?, 'exercise', ?, ?, 'kg', ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        athlete_id,
                        session_id,
                        row["exercise_id"],
                        row["exercise_name"],
                        row["load"],
                        row["sets"],
                        row["repetitions"],
                        row["load"],
                        row.get("load_unit", "kg"),
                        row.get("rpe", 0),
                        row.get("notes", ""),
                        recorded_at,
                    ),
                )
            else:
                connection.execute(
                    """
                    UPDATE performance_stats
                    SET value=?, unit='kg', sets=?, repetitions=?, load=?,
                        load_unit=?, rpe=?, notes=?, recorded_at=?
                    WHERE id=?
                    """,
                    (
                        row["load"],
                        row["sets"],
                        row["repetitions"],
                        row["load"],
                        row.get("load_unit", "kg"),
                        row.get("rpe", 0),
                        row.get("notes", ""),
                        recorded_at,
                        row["performance_id"],
                    ),
                )

        connection.execute(
            """
            UPDATE sessions
            SET status='completed', created_at=CURRENT_TIMESTAMP
            WHERE id=?
            """,
            (session_id,),
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
```[cite: 23]

#### B. Le planificateur d'arrière-plan autonome : `app/core/session_scheduler.py`
Intègre proprement les signaux PySide6 pour surveiller les échéances des séances[cite: 26] :

```python
# app/core/session_scheduler.py
from PySide6.QtCore import QObject, QTimer, Signal
import sqlite3
from datetime import datetime

class SessionScheduler(QObject):
    """Moteur autonome de suivi des séances et d'envoi des notifications[cite: 26]."""
    
    session_status_changed = Signal(int, str) # session_id, new_status
    notification_triggered = Signal(str, str) # recipient_role, message

    def __init__(self, db_path: str, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        
        # Vérification toutes les 60 secondes
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.check_scheduled_sessions)
        self.timer.start(60000)

    def check_scheduled_sessions(self):
        if not self.db_path:
            return

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Marquer les séances expirées (non exécutées)
                cursor.execute("""
                    SELECT id, title, athlete_id FROM sessions
                    WHERE status = 'Planifiée' AND datetime(session_date, '+' || duration || ' minutes') < datetime(?);
                """, (now_str,))
                
                missed_sessions = cursor.fetchall()

                for session_id, title, athlete_id in missed_sessions:
                    cursor.execute("UPDATE sessions SET status = 'Non Exécutée' WHERE id = ?;data", (session_id,))
                    self.session_status_changed.emit(session_id, "Non Exécutée")
                    
                    msg = f"La séance '{title}' n'a pas été exécutée dans le temps imparti."
                    self.notification_triggered.emit("COACH", msg)

                conn.commit()
        except Exception as e:
            print(f"[SessionScheduler] Erreur d'automatisation : {e}")
```[cite: 26]