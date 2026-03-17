"""
server.py — Point d'entrée FastAPI avec dashboard et API Jarvis.
Accessible sur http://localhost:5000
"""
import os
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from api.routes_chat import router as chat_router
from api.routes_tests import router as tests_router
from api.routes_audio import router as audio_router
from api.routes_system import router as system_router
from api.routes_files import router as files_router

IN_DOCKER = os.path.exists('/.dockerenv')
START_TIME = time.time()
BASE_DIR = os.path.dirname(__file__)
DASHBOARD_DIR = os.path.join(BASE_DIR, "dashboard")


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("🤖 Jarvis Dashboard démarré sur http://0.0.0.0:5000")
    yield


app = FastAPI(title="Jarvis Dashboard", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5000", "http://127.0.0.1:5000", "*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers API
app.include_router(chat_router)
app.include_router(tests_router)
app.include_router(audio_router)
app.include_router(system_router)
app.include_router(files_router)


@app.get("/api/status")
async def status():
    from core import memory
    from core.llm import MODEL_ID

    historique = memory.obtenir_historique()
    return {
        "status": "online",
        "model": MODEL_ID,
        "mode": "docker" if IN_DOCKER else "native",
        "memory_count": len(historique),
        "uptime_seconds": int(time.time() - START_TIME),
    }


# Fichiers statiques du dashboard
if os.path.isdir(DASHBOARD_DIR):
    app.mount("/static", StaticFiles(directory=DASHBOARD_DIR), name="static")


@app.get("/")
async def index():
    index_path = os.path.join(DASHBOARD_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Dashboard non trouvé. Vérifier le dossier dashboard/"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=5000, reload=False)
