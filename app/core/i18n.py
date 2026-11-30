# app/core/i18n.py
from PySide6.QtCore import QObject, Signal

TRANSLATIONS = {
    "FR": {
        # Navigation & Général
        "dashboard": "Tableau de bord",
        "athletes": "Athlètes",
        "sessions": "Séances",
        "analytics": "Analytiques",
        "gamification": "Gamification",
        "library": "Bibliothèque",
        "settings": "Paramètres",
        "welcome": "👋 Bienvenue, Super Admin",
        "subtitle": "Voici ce qui se passe avec vos athlètes aujourd'hui.",
        "add_athlete": "+ Ajouter un athlète",
        "schedule_session": "📅 Planifier une séance",
        "refresh": "🔄 Rafraîchir",
        "menu_principal": "Menu Principal",
        "nav_dashboard": "📊 Tableau de Bord Coach",
        "nav_athletes": "👥 Gestion des Athlètes",
        "nav_sessions": "📅 Planification Séances",
        "nav_periodization": "📈 Périodisation & Cycles",
        "nav_library": "🔥 Catalogue Tendances VIP",
        "nav_ai_media": "🤖 Studio IA Médias",
        "nav_media_import": "📁 Import Média & Vidéos",
        "nav_avatar": "👤 Avatar 3D Captation",
        "nav_analytics": "📈 Analyses de Performance",
        "nav_gamification": "🏆 Gamification XP",
        "nav_practitioner": "🚀 Espace Pratiquant / VIP",
        "nav_admin": "⚡ Administration Système",
        "nav_settings": "⚙️ Paramètres & Langue",

        # MediaImportView & Galerie
        "media_import_title": "Import Médias & Galerie Athlète",
        "media_import_subtitle": "Importez, conservez et exploitez vos vidéos et images en continu",
        "ingestion_params": "Paramètres d'ingestion",
        "exercise_title": "Titre de l'exercice / média",
        "training_category": "Catégorie d'entraînement",
        "source_file": "Fichier(s) source(s)",
        "browse": "Parcourir",
        "import_store": "Importer & Stocker",
        "preview_title": "Lecteur & Aperçu Persistant",
        "no_media": "Aucun média sélectionné. Cliquez sur une carte de la galerie ou importez un fichier.",
        "play": "▶ Lecture",
        "pause": "⏸ Pause",
        "attention": "Attention",
        "select_media_warning": "Veuillez sélectionner au moins un fichier média avant l'importation.",
        "success": "Succès",
        "error": "Erreur",
        "gallery_title": "Galerie Persistante (Stockage & BDD)",
        "filter_all": "Tous",
        "filter_videos": "Vidéos",
        "filter_images": "Images",
        "select_all": "Tout sélectionner",
        "clear_selection": "Désélectionner",
        "delete_selected": "Supprimer sélection",
        "send_ai_studio": "🤖 Envoyer vers Studio IA",
        "send_avatar_3d": "👤 Envoyer vers Avatar 3D",
        "gallery_empty": "Aucun média stocké pour le moment. Importez une vidéo ou une image pour démarrer.",
    },
    "EN": {
        # Navigation & General
        "dashboard": "Dashboard",
        "athletes": "Athletes",
        "sessions": "Sessions",
        "analytics": "Analytics",
        "gamification": "Gamification",
        "library": "Library",
        "settings": "Settings",
        "welcome": "👋 Welcome back, Super Admin",
        "subtitle": "Here is what's happening with your athletes today.",
        "add_athlete": "+ Add Athlete",
        "schedule_session": "📅 Schedule Session",
        "refresh": "🔄 Refresh",
        "menu_principal": "Main Menu",
        "nav_dashboard": "📊 Coach Dashboard",
        "nav_athletes": "👥 Athletes Management",
        "nav_sessions": "📅 Session Planning",
        "nav_periodization": "📈 Periodization & Cycles",
        "nav_library": "🔥 VIP Trends Catalog",
        "nav_ai_media": "🤖 AI Media Studio",
        "nav_media_import": "📁 Media & Video Import",
        "nav_avatar": "👤 3D Avatar Capture",
        "nav_analytics": "📈 Performance Analytics",
        "nav_gamification": "🏆 XP Gamification",
        "nav_practitioner": "🚀 Practitioner / VIP Space",
        "nav_admin": "⚡ System Administration",
        "nav_settings": "⚙️ Settings & Language",

        # MediaImportView & Gallery
        "media_import_title": "Media Import & Athlete Gallery",
        "media_import_subtitle": "Import, keep and use your videos and images continuously",
        "ingestion_params": "Ingestion parameters",
        "exercise_title": "Exercise / media title",
        "training_category": "Training category",
        "source_file": "Source file(s)",
        "browse": "Browse",
        "import_store": "Import & Store",
        "preview_title": "Persistent Player & Preview",
        "no_media": "No media selected. Click a gallery card or import a file.",
        "play": "▶ Play",
        "pause": "⏸ Pause",
        "attention": "Warning",
        "select_media_warning": "Please select at least one media file before importing.",
        "success": "Success",
        "error": "Error",
        "gallery_title": "Persistent Gallery (Storage & DB)",
        "filter_all": "All",
        "filter_videos": "Videos",
        "filter_images": "Images",
        "select_all": "Select all",
        "clear_selection": "Clear selection",
        "delete_selected": "Delete selected",
        "send_ai_studio": "🤖 Send to AI Studio",
        "send_avatar_3d": "👤 Send to 3D Avatar",
        "gallery_empty": "No stored media yet. Import a video or image to get started.",
    }
}


class LanguageManager(QObject):
    language_changed = Signal(str)

    def __init__(self):
        super().__init__()
        self.current_lang = "FR"

    def set_language(self, lang: str):
        clean_lang = "FR" if "FR" in str(lang).upper() else "EN"
        if clean_lang != self.current_lang:
            self.current_lang = clean_lang
            self.language_changed.emit(self.current_lang)

    def get_language(self) -> str:
        return self.current_lang

    def translate(self, key: str, default=None, **kwargs) -> str:
        lang_dict = TRANSLATIONS.get(self.current_lang, {})
        value = lang_dict.get(key)
        if value is None:
            fallback_dict = TRANSLATIONS.get("FR", {})
            value = fallback_dict.get(key, default if default is not None else key)
        if isinstance(value, str):
            return value.format(**kwargs) if kwargs else value
        return str(value)

    def t(self, key: str, default=None, **kwargs) -> str:
        return self.translate(key, default, **kwargs)

    def __call__(self, key: str) -> str:
        return self.translate(key)

    def tr(self, key: str) -> str:
        return self.translate(key)


i18n = LanguageManager()


def t(key: str, default=None, **kwargs) -> str:
    return i18n.translate(key, default, **kwargs)