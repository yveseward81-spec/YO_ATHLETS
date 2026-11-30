# app/ui/views/avatar/avatar_3d_view.py
import json
import random
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame, QComboBox, QMessageBox
from PySide6.QtCore import Qt, QTimer
from app.ui.theme import Theme
from app.database import save_biomechanical_capture, get_all_athletes
from app.ui.views.ai_media_view import Animation3DSimulatorCanvas

class Avatar3DView(QWidget):
    """Module de gestion de l'Avatar 3D interactif et de captation biomécanique coach."""

    def __init__(self, db_path: str = None, parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self.setup_ui()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(16)

        # En-tête
        header_card = QFrame()
        header_card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER};")
        h_layout = QVBoxLayout(header_card)
        h_layout.setContentsMargins(20, 16, 20, 16)

        lbl_title = QLabel("👤 Studio Avatar 3D & Captation Coach")
        lbl_title.setStyleSheet(f"font-size: 18px; font-weight: 800; color: {Theme.SECONDARY}; border: none;")
        
        lbl_sub = QLabel("Configurez votre avatar 3D interactif ou enregistrez vos séquences biomécaniques.")
        lbl_sub.setStyleSheet(f"font-size: 13px; color: {Theme.TEXT_MUTED}; border: none;")

        h_layout.addWidget(lbl_title)
        h_layout.addWidget(lbl_sub)
        main_layout.addWidget(header_card)

        # Corps principal
        body_layout = QHBoxLayout()
        body_layout.setSpacing(16)

        # Panneau de configuration
        left_card = QFrame()
        left_card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER}; padding: 16px;")
        l_layout = QVBoxLayout(left_card)
        l_layout.setSpacing(12)

        lbl_config = QLabel("Configuration & Ciblage Athlète")
        lbl_config.setStyleSheet(f"font-size: 15px; font-weight: 700; color: {Theme.SECONDARY}; border: none;")

        self.combo_athletes = QComboBox()
        self.load_athletes()

        self.combo_avatar_pose = QComboBox()
        self.combo_avatar_pose.addItems([
            "Posture 01 : Squat & Posture Biomécanique",
            "Posture 02 : Traction / Muscle-Up Street Workout",
            "Posture 03 : Gainage & Stabilité Core"
        ])

        self.btn_record = QPushButton("🔴 Enregistrer / Capturer la Séquence Coach")
        self.btn_record.setCursor(Qt.PointingHandCursor)
        self.btn_record.clicked.connect(self.simulate_recording)

        self.btn_sync = QPushButton("⚡ Synchroniser l'Avatar avec le Catalogue")
        self.btn_sync.setCursor(Qt.PointingHandCursor)
        self.btn_sync.setStyleSheet(f"background-color: {Theme.SUCCESS}; color: {Theme.BACKGROUND}; font-weight: 700; border-radius: 8px; padding: 10px; border: none;")
        self.btn_sync.clicked.connect(self.simulate_sync)

        l_layout.addWidget(lbl_config)
        l_layout.addWidget(QLabel("Athlète cible :"))
        l_layout.addWidget(self.combo_athletes)
        l_layout.addWidget(QLabel("Sélectionner la posture ou mouvement :"))
        l_layout.addWidget(self.combo_avatar_pose)
        l_layout.addStretch()
        l_layout.addWidget(self.btn_record)
        l_layout.addWidget(self.btn_sync)

        body_layout.addWidget(left_card, stretch=1)

        # Panneau de rendu visuel 3D interactif (remplacement du QLabel statique)
        right_card = QFrame()
        right_card.setStyleSheet(f"background-color: {Theme.SURFACE}; border-radius: 12px; border: 1px solid {Theme.BORDER}; padding: 16px;")
        r_layout = QVBoxLayout(right_card)
        r_layout.setSpacing(12)

        lbl_render_title = QLabel("Rendu 3D en Temps Réel (Interactif : Glisser pour pivoter, Molette pour zoomer)")
        lbl_render_title.setStyleSheet(f"font-size: 13px; font-weight: 700; color: {Theme.SECONDARY}; border: none;")

        self.canvas_3d = Animation3DSimulatorCanvas()
        r_layout.addWidget(lbl_render_title)
        r_layout.addWidget(self.canvas_3d, stretch=1)

        body_layout.addWidget(right_card, stretch=2)
        main_layout.addLayout(body_layout, stretch=1)

    def load_athletes(self):
        try:
            athletes = get_all_athletes(self.db_path) if self.db_path else []
            self.combo_athletes.clear()
            self.combo_athletes.addItem("Sélectionner un athlète...", None)
            for ath in athletes:
                self.combo_athletes.addItem(f"{ath['first_name']} {ath['last_name']}", ath['id'])
        except Exception as e:
            print(f"[Avatar3DView] Erreur chargement athlètes : {e}")

    def simulate_recording(self):
        athlete_id = self.combo_athletes.currentData()
        if not athlete_id:
            QMessageBox.warning(self, "Attention", "Veuillez sélectionner un athlète cible pour enregistrer la capture.")
            return

        pose = self.combo_avatar_pose.currentText()
        knee_angle = round(random.uniform(82.0, 95.0), 1)
        pelvis_stability = round(random.uniform(90.0, 99.0), 1)
        push_symmetry = round(random.uniform(94.0, 99.5), 1)
        joints_mock = json.dumps({"status": "captured", "pose": pose})

        success = save_biomechanical_capture(
            athlete_id=athlete_id,
            posture_type=pose,
            knee_angle=knee_angle,
            pelvis_stability=pelvis_stability,
            push_symmetry=push_symmetry,
            joints_json=joints_mock,
            db_path=self.db_path
        )

        if success:
            self.canvas_3d.angle_knee = knee_angle
            self.canvas_3d.pelvis_stability = pelvis_stability
            self.canvas_3d.push_symmetry = push_symmetry
            self.canvas_3d.update()
            QMessageBox.information(self, "Captation Coach", f"Séquence enregistrée et persistée en BDD pour : {pose}")
        else:
            QMessageBox.critical(self, "Erreur", "Impossible d'enregistrer la capture biomécanique.")

    def simulate_sync(self):
        QMessageBox.information(self, "Synchronisation", "L'avatar 3D a été synchronisé avec succès et assigné aux programmes !")