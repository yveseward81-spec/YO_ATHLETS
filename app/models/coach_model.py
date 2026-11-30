# app/models/coach_model.py
from dataclasses import dataclass
from typing import List, Optional
from datetime import datetime

@dataclass
class CoachOffer:
    id: str
    name: str
    description: str
    price: float
    stripe_price_id: str
    duration_weeks: int
    is_active: bool = True
    created_at: datetime = None

class CoachModel:
    """Logique métier Coach vendeur - ne touche pas à l'UI"""

    def __init__(self, db_session=None):
        self.db = db_session
        self._default_offers = [
            {
                "id": "cycle_debutant",
                "name": "Cycle Débutant",
                "description": "Reprise, mobilité, bases athlétiques. Parfait pour vendre l'entrée.",
                "price": 49.99,
                "stripe_price_id": "", # sera rempli depuis.env
                "duration_weeks": 8
            },
            {
                "id": "cycle_perf",
                "name": "Cycle Performance",
                "description": "Force, explosivité, prévention blessures. Ton best-seller.",
                "price": 99.99,
                "stripe_price_id": "",
                "duration_weeks": 12
            },
            {
                "id": "cycle_elite",
                "name": "Coaching Elite",
                "description": "Suivi 1-to-1, prog perso, accès complet.",
                "price": 199.00,
                "stripe_price_id": "",
                "duration_weeks": 12
            }
        ]

    def get_available_cycles(self) -> List[CoachOffer]:
        # TODO: Brancher sur ta DB +.env pour stripe_price_id
        import os
        default_price_id = os.getenv("STRIPE_PRICE_ID_DEFAULT", "")

        offers = []
        for data in self._default_offers:
            if data["id"] == "cycle_perf" and default_price_id:
                data["stripe_price_id"] = default_price_id
            offers.append(CoachOffer(**data, created_at=datetime.now()))
        return offers

    def get_cycle_by_id(self, cycle_id: str) -> Optional[CoachOffer]:
        for cycle in self.get_available_cycles():
            if cycle.id == cycle_id:
                return cycle
        return None