# Roadmap du Projet — YO ATHLETS

## 🚀 État Actuel (Accompli)
* [x] Initialisation de la base de données SQLite et du schéma global (`database.py`)[cite: 3, 7].
* [x] Implémentation du CRUD complet pour les athlètes (`add_athlete`, `get_all_athletes`, etc.)[cite: 3, 7].
* [x] Système centralisé i18n fonctionnel (FR / EN en temps réel)[cite: 1, 3, 6].
* [x] Vue de gamification & classement (`GamificationView`) avec thétmatisation néon[cite: 3].
* [x] Gestion des Séances (`sessions`) : Vue haute performance et modale interactive[cite: 3].
* [x] **Console Principale & Dashboard (`MainWindow` & `DashboardView`) :** Intégration de la navigation unifiée, des KPIs dynamiques, du compte à rebours de la prochaine séance et du journal d'auditing[cite: 1, 4].
* [x] **Bibliothèque d'Exercices (`ExerciseLibraryView`) :** Intégration complète dans la console de coaching.

## 📌 Prochaines Étapes (To-Do)
* [ ] **Authentification & Rôles :** Finaliser les flux de connexion (`LoginView`) et la gestion des tokens / magic codes pour les athlètes.
* [ ] **Analytique & Rapports Avancés :** Consolider les graphiques de performance (`AnalyticsView`) avec matplotlib.