from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
                               QTableWidget, QTableWidgetItem, QFrame, QScrollArea, QHeaderView)
from PySide6.QtCore import Qt
import sqlite3

class StatCard(QFrame):
    def __init__(self, title, value, color="#00e5ff"):
        super().__init__()
        self.setStyleSheet(f"""
            QFrame {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #111827, stop:1 #1f2937);
                     border: 1px solid {color}; border-radius: 16px; }}
            QLabel {{ border: none; }}
        """)
        l=QVBoxLayout(self)
        t=QLabel(title); t.setStyleSheet("color: #9ca3af; font-size: 11px; font-weight: 600; letter-spacing: 1px;")
        v=QLabel(value); v.setStyleSheet(f"color: {color}; font-size: 28px; font-weight: 800;")
        l.addWidget(t); l.addWidget(v)

class CoachView(QWidget):
    def __init__(self, db_path="yo_athlets.db"):
        super().__init__()
        self.db_path=db_path
        self.setStyleSheet("background-color: #0a0f1e;")
        root=QVBoxLayout(self); root.setContentsMargins(20,20,20,20); root.setSpacing(20)

        # HEADER
        header=QLabel("COACH CONTROL CENTER"); header.setStyleSheet("color: white; font-size: 22px; font-weight: 900; letter-spacing: 2px;")
        root.addWidget(header)

        # STATS ROW
        stats_row=QHBoxLayout()
        self.card_total=StatCard("TOTAL ATHLETES", "0", "#00e5ff")
        self.card_active=StatCard("ACTIFS", "0", "#10b981")
        self.card_xp=StatCard("XP DISTRIBUES", "0", "#f59e0b")
        stats_row.addWidget(self.card_total); stats_row.addWidget(self.card_active); stats_row.addWidget(self.card_xp)
        root.addLayout(stats_row)

        # TABLE
        table_frame=QFrame(); table_frame.setStyleSheet("QFrame{background: #111827; border-radius: 16px; border: 1px solid #1f2937;} QTableWidget{background: transparent; color: white; border: none; gridline-color: #1f2937;} QHeaderView::section{background: #0a0f1e; color: #9ca3af; padding: 8px; border: none; font-weight: 600;}")
        tl=QVBoxLayout(table_frame)
        tl.addWidget(QLabel("Vos Athlètes Premium"))
        self.table=QTableWidget(0,5); self.table.setHorizontalHeaderLabels(["EMAIL","NOM","XP","SESSIONS","LEVEL"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        tl.addWidget(self.table)
        root.addWidget(table_frame)

        # ACTIONS
        btn_row=QHBoxLayout()
        b1=QPushButton("↻ Actualiser"); b2=QPushButton("+ Assigner Cycle Premium")
        for b in (b1,b2):
            b.setCursor(Qt.PointingHandCursor)
            b.setStyleSheet("QPushButton{background: #00e5ff; color: black; padding: 10px 20px; border-radius: 10px; font-weight: 800;} QPushButton:hover{background: white;}")
        b1.clicked.connect(self.load_admin_data)
        btn_row.addWidget(b1); btn_row.addWidget(b2); btn_row.addStretch()
        root.addLayout(btn_row)

        self.load_admin_data()

    def load_admin_data(self):
        try:
            conn=sqlite3.connect(self.db_path); conn.row_factory=sqlite3.Row; cur=conn.cursor()
            cur.execute("SELECT email, first_name, last_name, xp, xp_points, total_sessions, level FROM athletes ORDER BY xp DESC")
            rows=cur.fetchall()
            self.card_total.findChildren(QLabel)[1].setText(str(len(rows)))
            self.card_active.findChildren(QLabel)[1].setText(str(len(rows)))
            total_xp=sum((r["xp"] or 0) for r in rows)
            self.card_xp.findChildren(QLabel)[1].setText(str(total_xp))
            self.table.setRowCount(len(rows))
            for i,r in enumerate(rows):
                self.table.setItem(i,0,QTableWidgetItem(r["email"]))
                self.table.setItem(i,1,QTableWidgetItem(f"{r['first_name']} {r['last_name']}"))
                self.table.setItem(i,2,QTableWidgetItem(str(r["xp"] or r["xp_points"] or 0)))
                self.table.setItem(i,3,QTableWidgetItem(str(r["total_sessions"] or 0)))
                self.table.setItem(i,4,QTableWidgetItem(str(r["level"] or "Bronze")))
            conn.close()
        except Exception as e:
            print(f"[CoachView] {e}")
