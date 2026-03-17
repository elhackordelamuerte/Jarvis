"""Tests LLM — Groq API."""
import os
import pytest


def test_groq_api_key_presente():
    """Test 1 : GROQ_API_KEY présente dans l'environnement."""
    from dotenv import load_dotenv
    load_dotenv()
    api_key = os.getenv("GROQ_API_KEY", "")
    assert api_key, "GROQ_API_KEY manquante dans .env — remplis le fichier .env"


def test_appel_api_reel():
    """Test 2 : Appel API réel — réponse non vide."""
    from dotenv import load_dotenv
    load_dotenv()
    if not os.getenv("GROQ_API_KEY"):
        pytest.skip("GROQ_API_KEY non définie")

    from core.llm import appeler_llm
    messages = [{"role": "user", "content": "Réponds juste : OK"}]
    reponse = appeler_llm(messages)
    assert reponse, "La réponse LLM est vide"
    assert len(reponse) > 0


def test_parser_outil():
    """Test 3 : Parser [OUTIL:search:météo] → outil=search, param=météo."""
    from core.llm import parser_outil

    texte = "Je vais chercher ça. [OUTIL:search:météo Paris]"
    nom, param = parser_outil(texte)
    assert nom == "search"
    assert param == "météo Paris"

    # Pas d'outil
    nom2, param2 = parser_outil("Bonjour, comment puis-je vous aider ?")
    assert nom2 is None
    assert param2 is None

    # Gmail lire
    nom3, param3 = parser_outil("[OUTIL:gmail_lire:]")
    assert nom3 == "gmail_lire"
    assert param3 == ""
