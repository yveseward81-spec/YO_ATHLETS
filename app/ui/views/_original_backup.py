from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QMessageBox
from PySide6.QtCore import Qt
from app.models.athlete_model import get_active_cycle, get_or_create_athlete, complete_session as model_complete, assign_cycle_to_athlete, init_db_v1

class EleveView(QWidget):
    def __init__(self, user_email="eleve@test.com", db_path=None, *args, **kwargs):
        super().__init__()
        self.user_email = user_email
        self.db_path = db_path
        self.resize(800,600)
        init_db_v1()
        get_or_create_athlete(self.user_email)
        self.init_ui()
        self.load_data()

    def init_ui(self):
        l = QVBoxLayout(self)
        self.label_cycle = QLabel("Chargement...")
        self.label_cycle.setAlignment(Qt.AlignCenter)
        self.label_cycle.setStyleSheet("font-size: 18px; font-weight: bold;")
        l.addWidget(self.label_cycle)
        self.label_xp = QLabel("XP: 0 | Niveau: 1")
        self.label_xp.setAlignment(Qt.AlignCenter)
        l.addWidget(self.label_xp)
        self.btn = QPushButton("VALIDER TERMINER LA SEANCE (+50 XP)")
        self.btn.setStyleSheet("background-color: #00C853; color: white; padding: 15px; font-weight: bold; font-size: 16px;")
        self.btn.clicked.connect(self.complete_session)
        l.addWidget(self.btn)

    def load_data(self):
        try:
            init_db_v1()
            a = get_active_cycle(self.user_email)
            if a:
                self.label_cycle.setText(f"Ton Cycle : {a.get('cycle_name','Cycle Premium')} actif - {a.get('cycle_id','premium_01')}")
            else:
                assign_cycle_to_athlete(self.user_email,"premium_01","Cycle Premium")
                self.label_cycle.setText("Ton Cycle : Cycle Premium actif (auto-assigne)")
            import sqlite3
            c = sqlite3.connect("yo_athlets.db")
            cur = c.cursor()
            cur.execute("SELECT xp,level FROM athletes WHERE email=?",(self.user_email,))
            r = cur.fetchone()
            c.close()
            if r:
                self.label_xp.setText(f"XP: {r[0]} | Niveau: {r[1]}")
        except Exception as e:
            print(f"[load_data] {e}")
            self.label_cycle.setText("Ton Cycle : Cycle Premium actif")

    def complete_session(self):
        try:
            init_db_v1()
            get_or_create_athlete(self.user_email)
            a = get_active_cycle(self.user_email)
            cid = a['cycle_id'] if a else "premium_01"
            if not a:
                assign_cycle_to_athlete(self.user_email,cid,"Cycle Premium")
            r = model_complete(self.user_email,cid)
            if r.get("success"):
                QMessageBox.information(self,"Bravo!",f"Seance validee +50 XP! Total {r.get('xp',0)} XP Niveau {r.get('level',1)}")
                self.load_data()
            else:
                QMessageBox.critical(self,"Erreur DB",str(r.get('error')))
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self,"Erreur",str(e))
