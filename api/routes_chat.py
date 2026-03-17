"""
routes_chat.py — POST /api/chat
Utilise core/llm.py + core/memory.py, détecte et exécute les [OUTIL:x:y].
"""
import time
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class ChatRequest(BaseModel):
    message: str


@router.post("/api/chat")
async def chat(req: ChatRequest):
    from core import llm, memory
    from tools import search_tool, gmail_tool, system_tool

    start = time.time()
    memory.ajouter("user", req.message)
    historique = memory.obtenir_historique()

    reponse = llm.appeler_llm(historique)

    outil_nom, outil_param = llm.parser_outil(reponse)
    tool_used = None

    if outil_nom:
        tool_used = outil_nom
        try:
            if outil_nom == "search":
                resultat = search_tool.rechercher(outil_param)
            elif outil_nom == "gmail_lire":
                resultat = gmail_tool.lire_mails()
            elif outil_nom == "gmail_envoyer":
                parts = outil_param.split("|", 2)
                resultat = gmail_tool.envoyer_mail(*parts) if len(parts) == 3 else "Paramètres invalides"
            elif outil_nom == "fichier_créer":
                parts = outil_param.split("|", 1)
                resultat = system_tool.creer_fichier(*parts) if len(parts) == 2 else "Paramètres invalides"
            elif outil_nom == "fichier_lire":
                resultat = system_tool.lire_fichier(outil_param)
            elif outil_nom == "fichiers_liste":
                resultat = system_tool.lister_fichiers()
            else:
                resultat = f"Outil inconnu : {outil_nom}"

            messages_avec_resultat = historique + [
                {"role": "assistant", "content": reponse},
                {"role": "user", "content": f"Résultat de l'outil {outil_nom} : {resultat}"},
            ]
            reponse = llm.appeler_llm(messages_avec_resultat)
        except Exception as e:
            reponse = f"Erreur lors de l'exécution de l'outil {outil_nom} : {e}"

    memory.ajouter("assistant", reponse)
    duration_ms = int((time.time() - start) * 1000)

    return {
        "response": reponse,
        "tool_used": tool_used,
        "duration_ms": duration_ms,
    }
