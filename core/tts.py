"""
TTS - Text To Speech
Utilise Kokoro-82M en mode natif, ou print()+WAV en mode Docker.
"""
import os
import re

IN_DOCKER = os.path.exists('/.dockerenv')
WAV_OUTPUT = "/app/data/last_response.wav"

_kokoro_pipeline = None


def _get_pipeline():
    global _kokoro_pipeline
    if _kokoro_pipeline is None:
        try:
            from kokoro import KPipeline
            _kokoro_pipeline = KPipeline(lang_code='f')
            print("[TTS] Pipeline Kokoro chargée (lang='f', voix='ff_siwis').")
        except Exception as e:
            print(f"[TTS] Erreur chargement Kokoro : {e}")
            _kokoro_pipeline = None
    return _kokoro_pipeline


def _decouper_phrases(texte: str) -> list:
    """Découpe le texte en phrases pour éviter les coupures audio."""
    phrases = re.split(r'(?<=[.!?])\s+', texte.strip())
    return [p for p in phrases if p]


def parler(texte: str) -> None:
    """
    Prononce le texte à voix haute.
    En mode Docker : affiche le texte + sauvegarde WAV.
    En mode natif : joue le son via sounddevice.
    """
    if not texte:
        return

    if IN_DOCKER:
        print(f"🤖 Jarvis : {texte}")
        _sauvegarder_wav(texte)
        return

    # Mode natif : lecture audio
    try:
        import sounddevice as sd
        import numpy as np

        pipeline = _get_pipeline()
        if pipeline is None:
            print(f"🤖 Jarvis : {texte}")
            return

        phrases = _decouper_phrases(texte)
        for phrase in phrases:
            generator = pipeline(phrase, voice='ff_siwis')
            for _, _, audio in generator:
                if audio is not None and len(audio) > 0:
                    sd.play(audio, samplerate=24000)
                    sd.wait()

    except Exception as e:
        print(f"[TTS] Erreur lors de la synthèse : {e}")
        print(f"🤖 Jarvis : {texte}")


def _sauvegarder_wav(texte: str) -> None:
    """Sauvegarde la synthèse vocale en fichier WAV (mode Docker)."""
    try:
        import soundfile as sf
        import numpy as np

        pipeline = _get_pipeline()
        if pipeline is None:
            return

        os.makedirs(os.path.dirname(WAV_OUTPUT), exist_ok=True)
        audio_complet = []

        phrases = _decouper_phrases(texte)
        for phrase in phrases:
            generator = pipeline(phrase, voice='ff_siwis')
            for _, _, audio in generator:
                if audio is not None and len(audio) > 0:
                    audio_complet.append(audio)

        if audio_complet:
            import numpy as np
            audio_final = np.concatenate(audio_complet)
            sf.write(WAV_OUTPUT, audio_final, 24000)
            print(f"[TTS] Audio sauvegardé → {WAV_OUTPUT}")

    except Exception as e:
        print(f"[TTS] Impossible de sauvegarder WAV : {e}")


def generer_audio(texte: str) -> list:
    """Génère et retourne les chunks audio sans les jouer (pour les tests)."""
    try:
        pipeline = _get_pipeline()
        if pipeline is None:
            return []
        chunks = []
        for phrase in _decouper_phrases(texte):
            generator = pipeline(phrase, voice='ff_siwis')
            for _, _, audio in generator:
                if audio is not None:
                    chunks.append(audio)
        return chunks
    except Exception as e:
        print(f"[TTS] Erreur génération audio : {e}")
        return []
