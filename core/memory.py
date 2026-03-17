"""
Mémoire conversationnelle — 20 derniers échanges en JSON local.
"""
import os
import json

IN_DOCKER = os.path.exists('/.dockerenv')
MAX_HISTORY = 20

if IN_DOCKER:
    MEMORY_PATH = "/app/data/memory.json"
else:
    MEMORY_PATH = os.path.expanduser("~/assistant-ia/data/memory.json")

_historique: list = []


def _charger() -> None:
    global _historique
    try:
        if os.path.exists(MEMORY_PATH):
            with open(MEMORY_PATH, "r", encoding="utf-8") as f:
                _historique = json.load(f)
    except Exception as e:
        print(f"[Memory] Erreur chargement : {e}")
        _historique = []


def _sauvegarder() -> None:
    try:
        os.makedirs(os.path.dirname(MEMORY_PATH), exist_ok=True)
        with open(MEMORY_PATH, "w", encoding="utf-8") as f:
            json.dump(_historique, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[Memory] Erreur sauvegarde : {e}")


def ajouter(role: str, contenu: str) -> None:
    """Ajoute un message à l'historique et tronque si nécessaire."""
    _historique.append({"role": role, "content": contenu})
    if len(_historique) > MAX_HISTORY * 2:
        del _historique[:-MAX_HISTORY * 2]
    _sauvegarder()


def obtenir_historique() -> list:
    """Retourne l'historique au format messages Groq."""
    return list(_historique)


def effacer() -> None:
    """Vide l'historique."""
    global _historique
    _historique = []
    _sauvegarder()


# Chargement automatique au démarrage du module
_charger()
