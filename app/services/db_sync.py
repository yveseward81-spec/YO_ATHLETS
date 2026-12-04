import os
import shutil
from pathlib import Path
from huggingface_hub import HfApi, hf_hub_download

DB_PATH = Path("database/yo_athlets.db")
REPO_ID = os.getenv("HF_DB_REPO_ID", "")
HF_TOKEN = os.getenv("HF_TOKEN", "")


def pull_db() -> None:
    if not REPO_ID or not HF_TOKEN:
        return
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    cached_file = hf_hub_download(
        repo_id=REPO_ID,
        filename="yo_athlets.db",
        repo_type="dataset",
        token=HF_TOKEN,
        force_download=True,
    )
    shutil.copy2(cached_file, DB_PATH)


def push_db() -> None:
    if not REPO_ID or not HF_TOKEN or not DB_PATH.exists():
        return
    api = HfApi(token=HF_TOKEN)
    api.upload_file(
        path_or_fileobj=str(DB_PATH),
        path_in_repo="yo_athlets.db",
        repo_id=REPO_ID,
        repo_type="dataset",
        commit_message="Sync yo_athlets.db",
    )
