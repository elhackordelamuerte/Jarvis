"""
LLM - Interface avec Groq API (llama-3.1-8b-instant).
Gestion des outils via format [OUTIL:nom:paramètre].
"""
import os
import re
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
MODEL_ID = "llama-3.1-8b-instant"

SYSTEM_PROMPT = """Tu es Jarvis, assistant IA vocal personnel tournant sur Raspberry Pi 4.
Réponds TOUJOURS en français. Sois concis (2-3 phrases max pour les réponses vocales).
Pour utiliser un outil, utilise EXACTEMENT ce format :
[OUTIL:nom_outil:paramètre]

Outils disponibles :
- [OUTIL:search:ta requête] → recherche web
- [OUTIL:gmail_lire:] → lire les 5 derniers mails
- [OUTIL:gmail_envoyer:email@dest.com|Sujet|Corps] → envoyer mail
- [OUTIL:fichier_créer:nom.txt|contenu] → créer fichier
- [OUTIL:fichier_lire:nom.txt] → lire fichier
- [OUTIL:fichiers_liste:] → lister fichiers
- [OUTIL:image_dl:https://url.jpg|nom.jpg] → télécharger image"""

_client = None


def _get_client():
    global _client
    if _client is None:
        try:
            from groq import Groq
            if not GROQ_API_KEY:
                raise ValueError("GROQ_API_KEY manquante dans .env")
            _client = Groq(api_key=GROQ_API_KEY)
        except Exception as e:
            print(f"[LLM] Erreur initialisation Groq : {e}")
            _client = None
    return _client


def parser_outil(texte: str) -> tuple:
    """
    Détecte et parse [OUTIL:nom:paramètre] dans la réponse.
    Retourne (nom_outil, paramètre) ou (None, None).
    """
    match = re.search(r'\[OUTIL:([^:]+):([^\]]*)\]', texte)
    if match:
        return match.group(1).strip(), match.group(2).strip()
    return None, None


def appeler_llm(messages: list) -> str:
    """
    Envoie les messages à Groq et retourne la réponse texte.
    messages = [{"role": "user"/"assistant", "content": "..."}]
    """
    try:
        client = _get_client()
        if client is None:
            return "Désolé, je ne peux pas me connecter au service IA."

        messages_complets = [{"role": "system", "content": SYSTEM_PROMPT}] + messages

        completion = client.chat.completions.create(
            model=MODEL_ID,
            messages=messages_complets,
            temperature=0.7,
            max_tokens=512,
        )
        return completion.choices[0].message.content.strip()

    except Exception as e:
        print(f"[LLM] Erreur appel API : {e}")
        return "Désolé, une erreur s'est produite lors de la réflexion."
