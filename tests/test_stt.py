"""Tests STT — faster-whisper."""
import os
import numpy as np
import pytest


def test_import_faster_whisper():
    """Test 1 : Import et chargement Whisper sans erreur."""
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel("tiny", device="cpu", compute_type="int8")
        assert model is not None
    except ImportError:
        pytest.skip("faster-whisper non installé")


def test_docker_mode_utilise_input(monkeypatch):
    """Test 2 : En mode Docker → input() est utilisé."""
    monkeypatch.setenv("IN_DOCKER_TEST", "1")
    # Simuler l'environnement Docker
    import builtins
    inputs = iter(["bonjour jarvis"])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))

    # Patcher la détection Docker
    import core.stt as stt_module
    original = stt_module.IN_DOCKER
    stt_module.IN_DOCKER = True
    try:
        resultat = stt_module.transcrire_depuis_micro()
        assert resultat == "bonjour jarvis"
    finally:
        stt_module.IN_DOCKER = original


def test_transcription_silence():
    """Test 3 : Transcription d'un WAV de silence de 1 seconde."""
    try:
        import soundfile as sf
        import tempfile

        # Créer 1 seconde de silence à 16 kHz
        silence = np.zeros(16000, dtype=np.float32)
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            chemin = f.name
        sf.write(chemin, silence, 16000)

        from core.stt import transcrire_wav
        resultat = transcrire_wav(chemin)
        # Le modèle peut retourner chaîne vide ou un texte sur du silence
        assert isinstance(resultat, str)

        os.unlink(chemin)
    except ImportError:
        pytest.skip("soundfile non installé")
