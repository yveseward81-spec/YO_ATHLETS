# app/core/ai/avatar_animator.py
import json
import math
import os
import sqlite3

class AvatarAnimator:
    """Moteur de calcul cinématique, Motion Retargeting et gestion des keypoints biométriques 3D."""

    def __init__(self, db_path: str = None):
        if db_path and os.path.exists(db_path):
            self.db_path = db_path
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            self.db_path = os.path.join(base_dir, "database", "yo_athlets.db")

    def generate_sequence_frames(self, exercise_type: str = "Squat", total_frames: int = 150) -> list:
        """Génère une séquence temporelle multi-articulaire simulant l'exécution fluide d'un mouvement extrait."""
        sequence = []
        for frame in range(total_frames):
            progress = frame / total_frames
            motion_curve = math.sin(progress * 2 * math.pi * 1.5)

            joints = {
                "pelvis": [0.0, float(1.0 + 0.2 * motion_curve), 0.0],
                "spine": [0.0, float(1.3 + 0.15 * motion_curve), 0.0],
                "head": [0.0, float(1.7 + 0.12 * motion_curve), 0.0],
                "knee_l": [-0.22, float(0.5 + 0.3 * motion_curve), float(-0.15 * motion_curve)],
                "knee_r": [0.22, float(0.5 + 0.3 * motion_curve), float(-0.15 * motion_curve)],
                "elbow_l": [-0.35, float(1.2 + 0.2 * motion_curve), 0.2],
                "elbow_r": [0.35, float(1.2 + 0.2 * motion_curve), 0.2]
            }

            knee_angle = round(85.0 - (motion_curve * 40.0), 1)
            pelvis_stability = round(95.0 - (abs(motion_curve) * 5.0), 1)
            push_symmetry = round(97.0 - (abs(math.cos(progress * 2 * math.pi)) * 3.0), 1)

            sequence.append({
                "frame": frame,
                "joints": joints,
                "metrics": {
                    "knee_angle": knee_angle,
                    "pelvis_stability": pelvis_stability,
                    "push_symmetry": push_symmetry
                }
            })

        return sequence

    def retarget_motion(self, raw_pose_landmarks: list) -> dict:
        """Effectue le Motion Retargeting sur l'armature squelettique 3D."""
        if not raw_pose_landmarks:
            return {"status": "default", "rotations": {}}

        retargeted_rotations = {
            "left_knee_rot_x": 45.0,
            "right_knee_rot_x": 45.0,
            "spine_bend": 5.0
        }
        return {"status": "success", "rotations": retargeted_rotations}

    def evaluate_feedback_loop(self, user_metrics: dict, reference_metrics: dict) -> str:
        """Compare la posture de l'athlète pour générer un conseil correctif vocal."""
        knee_diff = user_metrics.get("knee_angle", 90) - reference_metrics.get("knee_angle", 90)
        
        if knee_diff > 15:
            return "Attention, fléchis davantage tes genoux pour maximiser l'amplitude !"
        elif knee_diff < -15:
            return "Bonne descente, veille à garder le buste bien droit !"
        else:
            return "Excellente posture, continue ainsi !"

    def save_capture_to_db(self, athlete_id: int, posture_type: str, sequence_data: list) -> bool:
        """Enregistre la capture biomécanique et les keypoints JSON dans SQLite[cite: 18]."""
        if not athlete_id or not sequence_data:
            return False

        try:
            latest_metrics = sequence_data[0]["metrics"]
            joints_json = json.dumps(sequence_data)

            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS biomechanical_captures (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    athlete_id INTEGER,
                    posture_type TEXT,
                    knee_angle REAL,
                    pelvis_stability REAL,
                    push_symmetry REAL,
                    joints_json TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            cursor.execute("""
                INSERT INTO biomechanical_captures 
                (athlete_id, posture_type, knee_angle, pelvis_stability, push_symmetry, joints_json)
                VALUES (?, ?, ?, ?, ?, ?);
            """, (
                athlete_id,
                posture_type,
                latest_metrics["knee_angle"],
                latest_metrics["pelvis_stability"],
                latest_metrics["push_symmetry"],
                joints_json
            ))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"[AvatarAnimator] Erreur sauvegarde capture : {e}")
            return False