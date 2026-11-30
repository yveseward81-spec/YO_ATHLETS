# Charte du Projet — YO ATHLETS

## 🎯 Vision & Objectifs
**YO ATHLETES** est une application de coaching et de suivi sportif haute performance, orientée sur l'accompagnement personnalisé, la gestion des entraînements et la gamification.

## 🛠️ Stack Technique Figée & Non Négociable
* **Langage :** Python POO, architecture modulaire sous le package `app/`.
* **Interface Graphique :** PySide6 (`QWidget`, `QDialog`, `QMainWindow`, `QStackedWidget`) exclusivement.
* **Charte Graphique & Styles :** Aucun style QSS en dur dans les composants. Utilisation obligatoire des constantes de `app.ui.theme.Theme` (Style Sombre Néon / Urban Street Workout)[cite: 5].
* **Base de données :** SQLite3 via la couche d'abstraction et les scripts CRUD centralisés dans `app/core/database.py`[cite: 7].
* **Internationalisation (i18n) :** Aucun texte utilisateur en dur dans les interfaces. Utilisation systématique de la fonction `i18n("clé")` (support FR / EN)[cite: 1, 6].

## 👥 Rôles & Gouvernance
* **Lead Dev / Architecte :** Pilotage technique strict, respect des conventions de code, robustesse et maintenabilité.