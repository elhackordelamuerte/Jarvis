"""
Outils système — gestion de fichiers et téléchargement d'images.
"""
import os
import requests

IN_DOCKER = os.path.exists('/.dockerenv')

if IN_DOCKER:
    BASE_DIR = "/app/data/documents"
else:
    BASE_DIR = os.path.expanduser("~/Documents/assistant")

os.makedirs(BASE_DIR, exist_ok=True)


def _chemin_securise(nom_fichier: str) -> str:
    """Retourne le chemin complet en s'assurant qu'il reste dans BASE_DIR."""
    chemin = os.path.realpath(os.path.join(BASE_DIR, nom_fichier))
    base_reel = os.path.realpath(BASE_DIR)
    if not chemin.startswith(base_reel):
        raise ValueError(f"Accès refusé hors de {BASE_DIR}")
    return chemin


def creer_fichier(nom: str, contenu: str) -> str:
    """Crée ou écrase un fichier texte dans BASE_DIR."""
    try:
        chemin = _chemin_securise(nom)
        os.makedirs(os.path.dirname(chemin), exist_ok=True)
        with open(chemin, "w", encoding="utf-8") as f:
            f.write(contenu)
        return f"Fichier '{nom}' créé dans {BASE_DIR}."
    except ValueError as e:
        return str(e)
    except Exception as e:
        return f"Erreur création fichier : {e}"


def lire_fichier(nom: str) -> str:
    """Lit et retourne le contenu d'un fichier texte."""
    try:
        chemin = _chemin_securise(nom)
        if not os.path.exists(chemin):
            return f"Fichier '{nom}' introuvable."
        with open(chemin, "r", encoding="utf-8") as f:
            return f.read()
    except ValueError as e:
        return str(e)
    except Exception as e:
        return f"Erreur lecture fichier : {e}"


def lister_fichiers() -> str:
    """Liste les fichiers dans BASE_DIR."""
    try:
        fichiers = []
        for nom in sorted(os.listdir(BASE_DIR)):
            chemin = os.path.join(BASE_DIR, nom)
            taille = os.path.getsize(chemin)
            fichiers.append(f"{nom} ({taille} octets)")
        return "\n".join(fichiers) if fichiers else "Aucun fichier."
    except Exception as e:
        return f"Erreur liste fichiers : {e}"


def telecharger_image(url: str, nom: str) -> str:
    """Télécharge une image depuis une URL et la sauvegarde dans BASE_DIR."""
    try:
        chemin = _chemin_securise(nom)
        headers = {"User-Agent": "Mozilla/5.0"}
        resp = requests.get(url, headers=headers, timeout=15)
        resp.raise_for_status()
        with open(chemin, "wb") as f:
            f.write(resp.content)
        return f"Image téléchargée : {nom} ({len(resp.content)} octets)"
    except ValueError as e:
        return str(e)
    except requests.exceptions.Timeout:
        return "Erreur : téléchargement expiré (timeout)."
    except Exception as e:
        return f"Erreur téléchargement image : {e}"
