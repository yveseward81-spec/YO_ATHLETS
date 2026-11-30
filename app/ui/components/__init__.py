# app/ui/components/__init__.py
try:
    from .cycle_card import CycleCard
except ImportError as e:
    print(f"[WARN] CycleCard non chargé: {e}")
    CycleCard = None

__all__ = ["CycleCard"]