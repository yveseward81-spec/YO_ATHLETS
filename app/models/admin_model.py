# app/models/admin_model.py
import os
from typing import Dict, List

class AdminModel:
    """Phase 3 Jour 3 - Bug #8 Admin utile"""

    def __init__(self, db_session=None):
        self.db = db_session

    def get_dashboard_stats(self) -> Dict:
        # TODO: brancher sur ta vraie DB plus tard
        # Pour l'instant valeurs simulées mais structure prête
        try:
            if self.db:
                # Exemple futur
                # total_athletes = self.db.query(Athlete).count()
                pass
            return {
                "total_revenue": 1247.50,
                "total_athletes": 32,
                "total_coaches": 3,
                "active_cycles": 12
            }
        except Exception:
            return {
                "total_revenue": 0.0,
                "total_athletes": 0,
                "total_coaches": 0,
                "active_cycles": 0
            }

    def get_all_athletes(self) -> List[Dict]:
        # Mock en attendant ta DB
        return [
            {"id": 1, "name": "Julien M.", "email": "julien@test.com", "status": "Actif"},
            {"id": 2, "name": "Sarah K.", "email": "sarah@test.com", "status": "Actif"},
        ]

    def get_all_coaches(self) -> List[Dict]:
        return [
            {"id": 1, "name": "Coach Yo", "speciality": "Athlé"},
        ]

    def get_stripe_config_status(self) -> Dict[str, bool]:
        return {
            "secret_key": bool(os.getenv("STRIPE_SECRET_KEY")),
            "price_id": bool(os.getenv("STRIPE_PRICE_ID_DEFAULT")),
            "webhook": bool(os.getenv("STRIPE_WEBHOOK_SECRET")),
        }