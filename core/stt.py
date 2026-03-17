"""
STT - Speech To Text
Utilise faster-whisper en mode natif, ou input() en mode Docker.
"""
import os
import numpy as np

IN_DOCKER = os.path.exists('/.dockerenv')

_whisper_model = None


def _get_model():
    global _whisper_model
    if _whisper_model is None:
        try:
            from faster_whisper import WhisperModel
            _whisper_model = WhisperModel("tiny", device="cpu", compute_type="int8")
            print("[STT] Modèle Whisper 'tiny' chargé.")
        except Exception as e:
            print(f"[STT] Erreur chargement Whisper : {e}")
            _whisper_model = None
    return _whisper_model


def transcrire_depuis_micro() -> str:
    """
    Écoute le micro et retourne le texte transcrit.
    En mode Docker : utilise input() clavier.
    En mode natif : enregistre via sounddevice et transcrit avec Whisper.
    """
    if IN_DOCKER:
        try:
            texte = input("Vous : ").strip()
            return texte
        except (EOFError, KeyboardInterrupt):
            return ""

    # Mode natif : enregistrement audio
    try:
        import sounddevice as sd

        SAMPLE_RATE = 16000
        DUREE_SEC = 5

        print("[STT] Écoute en cours... (5s)")
        audio = sd.rec(
            int(DUREE_SEC * SAMPLE_RATE),
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="float32"
        )
        sd.wait()
        audio_mono = audio[:, 0]

        model = _get_model()
        if model is None:
            print("[STT] Modèle non disponible.")
            return ""

        segments, _ = model.transcribe(audio_mono, language="fr", beam_size=1)
        texte = " ".join(seg.text for seg in segments).strip()
        return texte

    except Exception as e:
        print(f"[STT] Erreur lors de la transcription : {e}")
        return ""


def transcrire_wav(chemin_wav: str) -> str:
    """Transcrit un fichier WAV. Utilisé par les tests."""
    try:
        model = _get_model()
        if model is None:
            return ""
        segments, _ = model.transcribe(chemin_wav, language="fr", beam_size=1)
        return " ".join(seg.text for seg in segments).strip()
    except Exception as e:
        print(f"[STT] Erreur transcription WAV : {e}")
        return ""
