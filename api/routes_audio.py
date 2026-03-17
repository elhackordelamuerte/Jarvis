"""
routes_audio.py — /api/mic/start, /api/tts/generate, /api/audio/{filename}
"""
import os
import time
from fastapi import APIRouter
from fastapi.responses import FileResponse
from pydantic import BaseModel

router = APIRouter()

IN_DOCKER = os.path.exists('/.dockerenv')
DATA_DIR = "/app/data" if IN_DOCKER else os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")


class MicRequest(BaseModel):
    duration: int = 5


class TTSRequest(BaseModel):
    text: str
    voice: str = "ff_siwis"


@router.post("/api/mic/start")
async def mic_start(req: MicRequest):
    if IN_DOCKER:
        return {
            "error": True,
            "message": (
                "Mode Docker : micro non disponible. "
                "Lance python server.py en mode natif pour tester le micro."
            ),
        }

    start = time.time()
    try:
        import sounddevice as sd
        import numpy as np
        from core.stt import _get_model

        SAMPLE_RATE = 16000
        duration = max(3, min(req.duration, 10))

        audio = sd.rec(
            int(duration * SAMPLE_RATE),
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="float32",
        )
        sd.wait()
        audio_mono = audio[:, 0]

        model = _get_model()
        if model is None:
            return {"error": True, "message": "Modèle Whisper non disponible."}

        segments, _ = model.transcribe(audio_mono, language="fr", beam_size=1)
        transcript = " ".join(seg.text for seg in segments).strip()
        duration_ms = int((time.time() - start) * 1000)

        return {"transcript": transcript, "duration_ms": duration_ms}

    except Exception as e:
        return {"error": True, "message": str(e)}


@router.post("/api/tts/generate")
async def tts_generate(req: TTSRequest):
    start = time.time()
    try:
        from kokoro import KPipeline
        import soundfile as sf
        import numpy as np
        import re

        os.makedirs(DATA_DIR, exist_ok=True)
        output_path = os.path.join(DATA_DIR, "tts_preview.wav")

        lang_code = "f" if req.voice.startswith("ff_") else "a"
        pipeline = KPipeline(lang_code=lang_code)

        def split_phrases(text):
            phrases = re.split(r'(?<=[.!?])\s+', text.strip())
            return [p for p in phrases if p]

        audio_chunks = []
        for phrase in split_phrases(req.text):
            generator = pipeline(phrase, voice=req.voice)
            for _, _, audio in generator:
                if audio is not None and len(audio) > 0:
                    audio_chunks.append(audio)

        if audio_chunks:
            audio_final = np.concatenate(audio_chunks)
            sf.write(output_path, audio_final, 24000)

        duration_ms = int((time.time() - start) * 1000)
        return {"file": "/api/audio/tts_preview.wav", "duration_ms": duration_ms}

    except Exception as e:
        return {"error": True, "message": str(e)}


@router.get("/api/audio/{filename}")
async def get_audio(filename: str):
    path = os.path.join(DATA_DIR, filename)
    if not os.path.exists(path):
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Fichier non trouvé")
    return FileResponse(path, media_type="audio/wav")
