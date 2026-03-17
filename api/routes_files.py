"""
routes_files.py — GET/POST/DELETE /api/files
Gestion des fichiers dans data/documents/
"""
import os
from datetime import datetime
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter()

IN_DOCKER = os.path.exists('/.dockerenv')
DATA_DIR = "/app/data" if IN_DOCKER else os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
DOCS_DIR = os.path.join(DATA_DIR, "documents")


def _ensure_docs_dir():
    os.makedirs(DOCS_DIR, exist_ok=True)


class FileWriteRequest(BaseModel):
    name: str
    content: str


@router.get("/api/files")
async def list_files():
    _ensure_docs_dir()
    try:
        files = []
        for fname in os.listdir(DOCS_DIR):
            fpath = os.path.join(DOCS_DIR, fname)
            if os.path.isfile(fpath):
                stat = os.stat(fpath)
                files.append({
                    "name": fname,
                    "size": stat.st_size,
                    "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M"),
                })
        files.sort(key=lambda x: x["modified"], reverse=True)
        return {"files": files}
    except Exception as e:
        return {"files": [], "error": str(e)}


@router.post("/api/files")
async def write_file(req: FileWriteRequest):
    _ensure_docs_dir()
    # Sécurité : pas de path traversal
    safe_name = os.path.basename(req.name)
    if not safe_name or safe_name != req.name:
        raise HTTPException(status_code=400, detail="Nom de fichier invalide")
    try:
        fpath = os.path.join(DOCS_DIR, safe_name)
        with open(fpath, "w", encoding="utf-8") as f:
            f.write(req.content)
        return {"success": True, "name": safe_name}
    except Exception as e:
        return {"success": False, "error": str(e)}


@router.get("/api/files/{name}")
async def read_file(name: str):
    _ensure_docs_dir()
    safe_name = os.path.basename(name)
    fpath = os.path.join(DOCS_DIR, safe_name)
    if not os.path.exists(fpath):
        raise HTTPException(status_code=404, detail="Fichier non trouvé")
    try:
        with open(fpath, "r", encoding="utf-8") as f:
            content = f.read()
        return {"name": safe_name, "content": content}
    except Exception as e:
        return {"error": str(e)}


@router.delete("/api/files/{name}")
async def delete_file(name: str):
    _ensure_docs_dir()
    safe_name = os.path.basename(name)
    fpath = os.path.join(DOCS_DIR, safe_name)
    if not os.path.exists(fpath):
        raise HTTPException(status_code=404, detail="Fichier non trouvé")
    try:
        os.remove(fpath)
        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}
