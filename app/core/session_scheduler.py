# app/core/session_scheduler.py
from PySide6.QtCore import QObject, QTimer, Signal
import sqlite3
from datetime import datetime

class SessionScheduler(QObject):
    """Moteur autonome de suivi des séances et d'envoi des notifications[cite: 25]."""
    
    session_status_changed = Signal(int, str) # session_id, new_status
    notification_triggered = Signal(str, str) # recipient_role, message

    def __init__(self, db_path: str, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        
        # Vérification automatique toutes les 60 secondes en arrière-plan
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.check_scheduled_sessions)
        self.timer.start(60000)

    def check_scheduled_sessions(self):
        """Vérifie les séances planifiées dépassées, les marque comme non exécutées et alimente audit_logs."""
        if not self.db_path:
            return

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        today_date_str = datetime.now().strftime("%Y-%m-%d")

        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # 1. Sélectionner les séances planifiées dont la date est dépassée et non exécutées
                cursor.execute("""
                    SELECT id, title, athlete_id FROM sessions
                    WHERE status = 'Planifiée' AND session_date < ?;
                """, (today_date_str,))
                
                missed_sessions = cursor.fetchall()

                for session_id, title, athlete_id in missed_sessions:
                    # Mise à jour du statut de la séance en base
                    cursor.execute("UPDATE sessions SET status = 'Non Exécutée' WHERE id = ?;", (session_id,))
                    self.session_status_changed.emit(session_id, "Non Exécutée")
                    
                    # 2. Alimentation obligatoire de la table d'audit audit_logs
                    audit_desc = f"Séance manquée ou expirée : '{title}' (ID Séance: {session_id})"
                    cursor.execute("""
                        INSERT INTO audit_logs (event_type, description, created_at)
                        VALUES (?, ?, ?);
                    """, ("ALERTE_SEANCE", audit_desc, now_str))

                    # Émission des signaux de notification pour le coach et l'administrateur
                    msg = f"Alerte : La séance '{title}' n'a pas été exécutée à la date prévue."
                    self.notification_triggered.emit("COACH", msg)
                    self.notification_triggered.emit("SUPER_ADMIN", msg)

                conn.commit()
        except Exception as e:
            print(f"[SessionScheduler] Erreur d'automatisation : {e}")