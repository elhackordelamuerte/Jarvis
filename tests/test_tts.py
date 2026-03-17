"""Tests TTS — Kokoro-82M."""
import os
import pytest


def test_import_kokoro():
    """Test 1 : Import et chargement Kokoro sans erreur."""
    try:
        from kokoro import KPipeline
        pipeline = KPipeline(lang_code='f')
        assert pipeline is not None
    except ImportError:
        pytest.skip("kokoro non installé")


def test_generation_audio_sans_lecture():
    """Test 2 : Génération audio 'test' sans jouer le son."""
    try:
        from core.tts import generer_audio
        chunks = generer_audio("test")
        # Doit retourner une liste (vide ou avec des arrays audio)
        assert isinstance(chunks, list)
    except ImportError:
        pytest.skip("kokoro non installé")


def test_docker_sauvegarde_wav(monkeypatch, tmp_path):
    """Test 3 : En mode Docker → sauvegarde WAV."""
    import core.tts as tts_module

    # Patcher IN_DOCKER et WAV_OUTPUT
    original_docker = tts_module.IN_DOCKER
    original_wav = tts_module.WAV_OUTPUT
    wav_test = str(tmp_path / "test_response.wav")
    tts_module.IN_DOCKER = True
    tts_module.WAV_OUTPUT = wav_test

    try:
        # parler() doit afficher le texte (print) et tenter de sauvegarder
        tts_module.parler("bonjour")
        # Le test passe si aucune exception n'est levée
    finally:
        tts_module.IN_DOCKER = original_docker
        tts_module.WAV_OUTPUT = original_wav
