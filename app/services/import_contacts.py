import sqlite3
import secrets
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Vérification du chemin de la base de données
target_db = os.path.join(BASE_DIR, "database", "YO ATHLETS.db")
root_db = os.path.join(BASE_DIR, "YO ATHLETS.db")
DB_PATH = target_db if os.path.exists(target_db) else root_db


def init_db_structure():
    """Ajoute les colonnes nécessaires si elles n'existent pas encore."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        columns_to_add = [
            ("email", "TEXT UNIQUE"),
            ("telephone", "TEXT"),
            ("adresse", "TEXT"),
            ("invite_token", "TEXT"),
            ("statut_compte", "TEXT DEFAULT 'invite'")
        ]
        for col_name, col_type in columns_to_add:
            try:
                cursor.execute(f"ALTER TABLE athletes ADD COLUMN {col_name} {col_type};")
            except sqlite3.OperationalError:
                pass
        conn.commit()


def import_contacts(contacts_list):
    """Insère ou met à jour les contacts dans SQLite."""
    init_db_structure()
    inserted = 0
    updated = 0

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        for person in contacts_list:
            nom = person.get("nom", "").strip()
            prenom = person.get("prenom", "").strip()
            email = person.get("email", "").strip().lower()
            telephone = person.get("telephone", "").strip()
            adresse = person.get("adresse", "").strip()
            
            invite_token = secrets.token_urlsafe(24)

            try:
                cursor.execute("""
                    INSERT INTO athletes (nom, prenom, email, telephone, adresse, invite_token, statut_compte)
                    VALUES (?, ?, ?, ?, ?, ?, 'invite');
                """, (nom, prenom, email, telephone, adresse, invite_token))
                inserted += 1
            except sqlite3.IntegrityError:
                cursor.execute("""
                    UPDATE athletes 
                    SET nom = ?, prenom = ?, telephone = ?, adresse = ?, invite_token = ?
                    WHERE email = ?;
                """, (nom, prenom, telephone, adresse, invite_token, email))
                updated += 1

        conn.commit()

    print(f"✅ Importation réussie : {inserted} ajouté(s), {updated} mis à jour.")


# Données de test
contacts_reels = [
    {
        "nom": "Martin",
        "prenom": "Alice",
        "email": "alice.martin@example.com",
        "telephone": "0612345678",
        "adresse": "10 Rue de Paris, 75001 Paris"
    },
    {
        "nom": "Bernard",
        "prenom": "Thomas",
        "email": "thomas.bernard@example.com",
        "telephone": "0687654321",
        "adresse": "45 Avenue Jean Jaurès, 69007 Lyon"
    }
]

if __name__ == "__main__":
    import_contacts(contacts_reels)