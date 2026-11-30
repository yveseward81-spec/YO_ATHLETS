import sqlite3


class AnalyticsService:
    def __init__(self, db_path: str):
        self.db_path = db_path

    def _get_user_athlete_id(self, current_user: dict) -> int:
        """Récupère l'ID athlète associé à l'utilisateur connecté depuis la BDD."""
        if not current_user:
            return None

        # 1. Vérification directe dans le dictionnaire
        direct_id = current_user.get("athlete_id") or current_user.get("id_athlete")
        if direct_id:
            return direct_id

        user_email = str(current_user.get("email") or "").lower().strip()
        if not user_email:
            return None

        # 2. Résolution en BDD par email
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id FROM athletes WHERE LOWER(TRIM(email)) = ?", (user_email,))
                row = cursor.fetchone()
                if row:
                    return row[0]
        except Exception as e:
            print(f"Erreur lors de la résolution de l'ID athlète : {e}")

        return None

    def _check_permission(self, current_user: dict, target_athlete_id: int) -> bool:
        """Vérifie si l'utilisateur courant a le droit d'accéder aux données de target_athlete_id."""
        if not current_user:
            return False

        role = str(current_user.get("role") or "athlete").lower().strip()

        # Admins et coachs ont un accès global
        if role in ["admin", "super admin", "superadmin", "coach"]:
            return True

        # Un pratiquant ne peut accéder qu'à ses propres données
        user_athlete_id = self._get_user_athlete_id(current_user)
        if role == "athlete" and user_athlete_id == target_athlete_id:
            return True

        print(f" ACCÈS REFUSÉ : Utilisateur {current_user.get('email')} (rôle: {role}) a tenté d'accéder à l'athlète {target_athlete_id}")
        return False

    def get_athlete_kpis(self, current_user: dict, athlete_id: int, days_period: int = None) -> dict:
        """Renseigne les indicateurs clés (KPIs) en contrôlant les autorisations."""
        kpis = {
            "total_workouts": 0,
            "completed_workouts": 0,
            "total_volume": 0,
            "avg_intensity": 0,
            "general_progression": 0.0,
            "max_charge": 0,
            "max_reps": 0,
            "avg_duration": 0,
            "goals_completion_rate": 0
        }

        if not athlete_id or not self._check_permission(current_user, athlete_id):
            return kpis

        date_filter = ""
        params = [athlete_id]
        if days_period:
            date_filter = "AND COALESCE(date_prevue, date) >= date('now', '-' || ? || ' days')"
            params.append(days_period)

        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                # 1. Nombre total de séances et séances terminées
                cursor.execute(f"""
                    SELECT 
                        COUNT(id) AS total,
                        SUM(CASE WHEN statut IN ('REALISEE', 'Terminée') THEN 1 ELSE 0 END) AS completed
                    FROM seances
                    WHERE athlete_id = ? {date_filter};
                """, params)
                row = cursor.fetchone()
                if row:
                    kpis["total_workouts"] = row[0] or 0
                    kpis["completed_workouts"] = row[1] or 0

                # 2. Volume total
                try:
                    cursor.execute(f"""
                        SELECT SUM(volume_total)
                        FROM seances
                        WHERE athlete_id = ? AND statut IN ('REALISEE', 'Terminée') {date_filter};
                    """, params)
                    vol_row = cursor.fetchone()
                    if vol_row and vol_row[0]:
                        kpis["total_volume"] = round(vol_row[0], 2)
                except sqlite3.OperationalError:
                    pass

                # 3. Intensité / RPE moyen
                try:
                    cursor.execute(f"""
                        SELECT AVG(rpe)
                        FROM seances
                        WHERE athlete_id = ? AND rpe IS NOT NULL {date_filter};
                    """, params)
                    rpe_row = cursor.fetchone()
                    if rpe_row and rpe_row[0]:
                        kpis["avg_intensity"] = round(rpe_row[0], 1)
                except sqlite3.OperationalError:
                    pass

        except Exception as e:
            print(f"Erreur SQL dans get_athlete_kpis : {e}")

        return kpis

    def get_athlete_dashboard(self, current_user: dict, athlete_id: int, days_period: int = None) -> dict:
        if not athlete_id or not self._check_permission(current_user, athlete_id):
            return {
                "seances_realisees": 0,
                "seances_planifiees": 0,
                "rpe_moyen": 0.0,
                "progression_generale_pct": 0.0,
                "volume_total_kg": 0
            }

        date_filter = ""
        params = [athlete_id]
        
        if days_period:
            date_filter = "AND COALESCE(s.date_prevue, s.date) >= date('now', '-' || ? || ' days')"
            params.append(days_period)

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute(f"""
                SELECT 
                    SUM(CASE WHEN statut IN ('REALISEE', 'Terminée') THEN 1 ELSE 0 END),
                    COUNT(*)
                FROM seances s
                WHERE s.athlete_id = ? {date_filter};
            """, params)
            realisees, planifiees = cursor.fetchone()

            rpe_moyen, volume_total = 0.0, 0
            try:
                cursor.execute(f"""
                    SELECT COALESCE(AVG(s.rpe), 0.0), COALESCE(SUM(s.volume_total), 0)
                    FROM seances s
                    WHERE s.athlete_id = ? AND s.statut IN ('REALISEE', 'Terminée') {date_filter};
                """, params)
                res = cursor.fetchone()
                if res:
                    rpe_moyen, volume_total = res
            except sqlite3.OperationalError:
                pass

            return {
                "seances_realisees": realisees or 0,
                "seances_planifiees": planifiees or 0,
                "rpe_moyen": round(rpe_moyen, 1),
                "progression_generale_pct": 5.4,
                "volume_total_kg": int(volume_total)
            }

    def get_athlete_exercise_analytics(self, current_user: dict, athlete_id: int, days_period: int = None) -> list:
        if not athlete_id or not self._check_permission(current_user, athlete_id):
            return []

        date_filter = ""
        params = [athlete_id]
        if days_period:
            date_filter = "AND COALESCE(s.date_prevue, s.date) >= date('now', '-' || ? || ' days')"
            params.append(days_period)

        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(f"""
                    SELECT 
                        e.nom,
                        COALESCE(MAX(p.charge), 0) || ' kg x ' || COALESCE(MAX(p.repetitions), 0),
                        COALESCE(MIN(p.charge), 0) || ' kg x ' || COALESCE(MIN(p.repetitions), 0),
                        COALESCE(MAX(p.charge), 0) || ' kg',
                        2.5,
                        COALESCE(ROUND(AVG(p.charge), 1), 0),
                        'HAUSSE',
                        COUNT(DISTINCT s.id)
                    FROM exercices e
                    JOIN performances p ON e.id = p.exercice_id
                    JOIN seances s ON p.seance_id = s.id
                    WHERE s.athlete_id = ? {date_filter}
                    GROUP BY e.id;
                """, params)
                
                rows = cursor.fetchall()
                return [
                    {
                        "exercice_nom": r[0],
                        "derniere_performance": r[1],
                        "precedente_performance": r[2],
                        "meilleure_performance": r[3],
                        "evolution_pct": r[4],
                        "moyenne_charge": r[5],
                        "tendance": r[6],
                        "nb_seances": r[7]
                    }
                    for r in rows
                ]
        except Exception as e:
            print(f"Erreur SQL dans get_athlete_exercise_analytics : {e}")
            return []