# app/core/media_importer.py
import os
import shutil
import uuid
from app.database import (
    BASE_DIR,
    DEFAULT_DB_PATH,
    ensure_media_storage,
    add_exercise_media,
)


class MediaImporter:
    """Service d'importation, de copie physique dans storage/ et d'enregistrement SQLite."""

    VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv", ".webm"}
    IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

    @classmethod
    def import_local_file(
        cls,
        source_path: str,
        title: str,
        category: str = "Général",
        db_path: str = DEFAULT_DB_PATH,
    ) -> dict:
        if not source_path or not os.path.exists(source_path):
            return {"success": False, "error": "Le fichier source est introuvable."}

        storage_paths = ensure_media_storage()
        ext = os.path.splitext(source_path)[1].lower()

        if ext in cls.VIDEO_EXTENSIONS:
            media_subfolder = "videos"
            media_type = "video"
            target_dir = storage_paths["videos"]
        elif ext in cls.IMAGE_EXTENSIONS:
            media_subfolder = "images"
            media_type = "image"
            target_dir = storage_paths["images"]
        else:
            return {"success": False, "error": f"Format de fichier non supporté : {ext}"}

        safe_slug = "".join([c if c.isalnum() else "_" for c in title]).strip("_").lower()
        if not safe_slug:
            safe_slug = "media"
        unique_suffix = uuid.uuid4().hex[:8]
        new_filename = f"{safe_slug}_{unique_suffix}{ext}"
        destination_path = os.path.join(target_dir, new_filename)

        try:
            # 1. Copie physique persistante dans storage/media/{videos|images}/
            shutil.copy2(source_path, destination_path)

            # 2. Chemin relatif normalisé depuis la racine du projet (ex: storage/media/videos/...)
            relative_path = os.path.relpath(destination_path, BASE_DIR).replace("\\", "/")

            # 3. Enregistrement en base SQLite avec file_path, media_type et ingested_at
            description = f"Importé et stocké dans storage/media/{media_subfolder}"
            exercise_id = add_exercise_media(
                titre=title.strip(),
                categorie=category.strip(),
                file_path=relative_path,
                media_type=media_type,
                description=description,
                db_path=db_path,
            )

            if exercise_id <= 0:
                return {"success": False, "error": "Échec de l'insertion dans la base SQLite."}

            return {
                "success": True,
                "id": exercise_id,
                "path": destination_path,
                "relative_path": relative_path,
                "media_type": media_type,
                "message": "Média importé, copié dans storage/ et enregistré dans la librairie avec succès !",
            }

        except Exception as e:
            return {"success": False, "error": f"Erreur lors de l'importation : {str(e)}"}