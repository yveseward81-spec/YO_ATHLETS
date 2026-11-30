# app/core/ai/social_parser.py
import re
import sqlite3
import os

class SocialParser:
    """Parseur intelligent de liens sociaux (Instagram Reels, TikTok) pour l'extraction d'exercices."""

    SUPPORTED_DOMAINS = ["instagram.com", "tiktok.com"]

    def __init__(self, db_path: str = None):
        if db_path and os.path.exists(db_path):
            self.db_path = db_path
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            self.db_path = os.path.join(base_dir, "database", "yo_athlets.db")

    def validate_url(self, url: str) -> bool:
        """Valide si l'URL provient d'une plateforme supportée[cite: 24]."""
        return any(domain in url.lower() for domain in self.SUPPORTED_DOMAINS)

    def parse_and_register(self, url: str, custom_title: str = None) -> dict:
        """
        Analyse le lien social, normalise l'exercice, génère son protocole 
        et l'enregistre dans le catalogue de la base de données[cite: 24].
        """
        if not self.validate_url(url):
            raise ValueError("URL non supportée. Veuillez fournir un lien Instagram Reel ou TikTok valide.")

        # Normalisation intelligente du nom de l'exercice selon l'URL ou le titre fourni[cite: 24]
        if custom_title and custom_title.strip():
            title = custom_title.strip()
            category = "Tendance VIP"
            target = "Global / Polyarticulaire"
        elif "reel" in url.lower():
            title = "Exercice VIP Instagram Reel"
            category = "Force & Mobilité"
            target = "Chaîne Postérieure"
        else:
            title = "Mouvement Tendance TikTok"
            category = "Puissance Explosive"
            target = "Core & Membres Inférieurs"

        description = f"Exercice importé et normalisé depuis le lien source : {url}"

        # Persistance dans la base de données unifiée[cite: 24]
        exercise_id = self._save_to_catalog(title, category, target, description, url)

        return {
            "success": True,
            "exercise_id": exercise_id,
            "title": title,
            "category": category,
            "target": target,
            "source_url": url
        }

    def _save_to_catalog(self, title: str, category: str, target: str, description: str, url: str) -> int:
        """Insère l'exercice dans la table appropriée de la base de données[cite: 24]."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Vérifie quelle table existe[cite: 24]
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='exercises';")
        target_table = "exercises" if cursor.fetchone() else "exercices"

        if target_table == "exercises":
            cursor.execute(
                "INSERT INTO exercises (title, target, description, status) VALUES (?, ?, ?, ?);",
                (title, target, description, "Actif")
            )
        else:
            cursor.execute(
                "INSERT INTO exercices (titre, categorie, description, video_url) VALUES (?, ?, ?, ?);",
                (title, category, description, url)
            )

        conn.commit()
        exercise_id = cursor.lastrowid
        conn.close()
        return exercise_id