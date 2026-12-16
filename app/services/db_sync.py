import os
import shutil
import sys
from pathlib import Path
from dotenv import load_dotenv
from huggingface_hub import HfApi, hf_hub_download

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
LOCAL_DEV_DIR = Path(r"C:\Projets\YO_ATHLETS")


def get_db_path() -> Path:
    env_db = os.getenv("DB_PATH", "").strip()
    if env_db:
        return Path(env_db)
    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        candidate = exe_dir / "database" / "yo_athlets.db"
        if candidate.exists() or (exe_dir / "database").exists():
            return candidate
    if (PROJECT_ROOT / "database" / "yo_athlets.db").exists():
        return PROJECT_ROOT / "database" / "yo_athlets.db"
    if LOCAL_DEV_DIR.exists():
        return LOCAL_DEV_DIR / "database" / "yo_athlets.db"
    return PROJECT_ROOT / "database" / "yo_athlets.db"


def _load_hf_config() -> tuple[str, str]:
    env_candidates = [
        PROJECT_ROOT / ".env",
        LOCAL_DEV_DIR / ".env",
        LOCAL_DEV_DIR / "dist" / ".env",
    ]
    if getattr(sys, "frozen", False):
        env_candidates.insert(0, Path(sys.executable).resolve().parent / ".env")
    for env_path in env_candidates:
        if env_path.exists():
            load_dotenv(env_path, override=True)
    repo_id = (os.getenv("HF_DB_REPO_ID") or os.getenv("HF_REPO_ID") or "yoathlets/yo-athlets-db").strip()
    token = (os.getenv("HF_TOKEN") or os.getenv("HUGGINGFACE_TOKEN") or "").strip()
    return repo_id, token


def pull_db() -> tuple[bool, str]:
    repo_id, token = _load_hf_config()
    if not repo_id or not token:
        return False, "Configuration Hugging Face incomplete (HF_TOKEN ou HF_DB_REPO_ID manquant)."
    db_path = get_db_path()
    try:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        cached_file = hf_hub_download(
            repo_id=repo_id,
            filename="yo_athlets.db",
            repo_type="dataset",
            token=token,
            force_download=True,
        )
        if not cached_file:
            return False, "Telechargement Hugging Face retourne vide (None)."
        shutil.copy2(cached_file, db_path)
        return True, f"Base telechargee depuis {repo_id} vers {db_path}."
    except Exception as exc:
        return False, f"Echec telechargement Hugging Face : {exc}"


def push_db() -> tuple[bool, str]:
    repo_id, token = _load_hf_config()
    if not repo_id or not token:
        return False, "Synchronisation Hugging Face ignoree : HF_TOKEN ou HF_DB_REPO_ID manquant."
    db_path = get_db_path()
    if not db_path.exists():
        return False, f"Synchronisation Hugging Face impossible : fichier local introuvable ({db_path})."
    try:
        api = HfApi(token=token)
        if api is None:
            return False, "Synchronisation Hugging Face impossible : client HfApi non initialise."
        api.upload_file(
            path_or_fileobj=str(db_path),
            path_in_repo="yo_athlets.db",
            repo_id=repo_id,
            repo_type="dataset",
            commit_message="Sync yo_athlets.db",
        )
        return True, f"Base synchronisee vers {repo_id} depuis {db_path}."
    except Exception as exc:
        return False, f"Echec synchronisation Hugging Face : {exc}"
