"""
routes_system.py — GET /api/logs, /api/memory, DELETE /api/memory
"""
import json
import os
import subprocess
from fastapi import APIRouter

router = APIRouter()

IN_DOCKER = os.path.exists('/.dockerenv')
DATA_DIR = "/app/data" if IN_DOCKER else os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
MEMORY_PATH = os.path.join(DATA_DIR, "memory.json")
LOG_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs", "jarvis.log")


@router.get("/api/logs")
async def get_logs(lines: int = 50):
    logs = []
    try:
        # Sur RPi : journalctl
        result = subprocess.run(
            ["journalctl", "-u", "jarvis", "-n", str(lines), "--no-pager", "--output=short"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0 and result.stdout.strip():
            logs = result.stdout.strip().split("\n")
        else:
            raise Exception("journalctl non disponible")
    except Exception:
        # Fallback : fichier log local
        try:
            if os.path.exists(LOG_FILE):
                with open(LOG_FILE, "r", encoding="utf-8") as f:
                    all_lines = f.readlines()
                    logs = [l.rstrip() for l in all_lines[-lines:]]
            else:
                logs = ["Aucun log disponible. Lance Jarvis pour générer des logs."]
        except Exception as e:
            logs = [f"Erreur lecture logs : {e}"]

    return {"logs": logs}


@router.get("/api/memory")
async def get_memory():
    try:
        if os.path.exists(MEMORY_PATH):
            with open(MEMORY_PATH, "r", encoding="utf-8") as f:
                messages = json.load(f)
        else:
            messages = []
        return {"messages": messages, "count": len(messages)}
    except Exception as e:
        return {"messages": [], "count": 0, "error": str(e)}


@router.delete("/api/memory")
async def clear_memory():
    try:
        from core import memory
        memory.effacer()
        return {"success": True, "message": "Mémoire vidée"}
    except Exception as e:
        return {"success": False, "error": str(e)}
