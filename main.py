"""
Jarvis — Assistant IA vocal
Point d'entrée principal.
"""
import os
import sys
from dotenv import load_dotenv

load_dotenv()

IN_DOCKER = os.path.exists('/.dockerenv')

# Affichage du mode au démarrage
if IN_DOCKER:
    print("🐳 Mode Docker détecté → Interface TEXTE (micro/speaker simulés)")
else:
    print("🎤 Mode natif détecté → Interface VOCALE complète")

from core import stt, tts, llm, memory
from tools import search_tool, gmail_tool, system_tool


def executer_outil(nom: str, param: str) -> str:
    """Dispatche l'appel vers le bon outil."""
    try:
        if nom == "search":
            return search_tool.rechercher(param)
        elif nom == "gmail_lire":
            return gmail_tool.lire_mails()
        elif nom == "gmail_envoyer":
            parties = param.split("|", 2)
            if len(parties) < 3:
                return "Format incorrect. Utilise : email|Sujet|Corps"
            return gmail_tool.envoyer_mail(parties[0], parties[1], parties[2])
        elif nom == "fichier_créer":
            parties = param.split("|", 1)
            if len(parties) < 2:
                return "Format incorrect. Utilise : nom.txt|contenu"
            return system_tool.creer_fichier(parties[0], parties[1])
        elif nom == "fichier_lire":
            return system_tool.lire_fichier(param)
        elif nom == "fichiers_liste":
            return system_tool.lister_fichiers()
        elif nom == "image_dl":
            parties = param.split("|", 1)
            if len(parties) < 2:
                return "Format incorrect. Utilise : https://url.jpg|nom.jpg"
            return system_tool.telecharger_image(parties[0], parties[1])
        else:
            return f"Outil inconnu : {nom}"
    except Exception as e:
        return f"Erreur outil '{nom}' : {e}"


def boucle_conversation():
    """Boucle principale de conversation."""
    assistant_name = os.getenv("ASSISTANT_NAME", "Jarvis")
    print(f"\n{'='*50}")
    print(f"  {assistant_name} est prêt. Dites 'au revoir' pour quitter.")
    print(f"{'='*50}\n")

    while True:
        try:
            # Écoute / saisie
            texte_utilisateur = stt.transcrire_depuis_micro()

            if not texte_utilisateur:
                continue

            # Commandes spéciales
            if any(mot in texte_utilisateur.lower() for mot in ["au revoir", "quitte", "arrête", "stop"]):
                tts.parler("Au revoir ! À bientôt.")
                break

            if texte_utilisateur.lower() in ["efface la mémoire", "reset mémoire"]:
                memory.effacer()
                tts.parler("Mémoire effacée.")
                continue

            # Ajouter à l'historique
            memory.ajouter("user", texte_utilisateur)

            # Appel LLM
            historique = memory.obtenir_historique()
            reponse = llm.appeler_llm(historique)

            # Vérifier si un outil est demandé
            nom_outil, param_outil = llm.parser_outil(reponse)
            if nom_outil:
                print(f"[Main] Outil détecté : {nom_outil}({param_outil})")
                resultat_outil = executer_outil(nom_outil, param_outil)

                # Reformuler avec le résultat de l'outil
                memory.ajouter("assistant", reponse)
                memory.ajouter("user", f"Résultat de l'outil {nom_outil} : {resultat_outil}")
                historique = memory.obtenir_historique()
                reponse_finale = llm.appeler_llm(historique)
            else:
                reponse_finale = reponse

            # Répondre
            memory.ajouter("assistant", reponse_finale)
            tts.parler(reponse_finale)

        except KeyboardInterrupt:
            print("\n[Main] Interruption clavier.")
            tts.parler("Au revoir !")
            break
        except Exception as e:
            print(f"[Main] Erreur inattendue : {e}")


if __name__ == "__main__":
    # Vérifier la clé API Groq
    if not os.getenv("GROQ_API_KEY"):
        print("\n⚠️  GROQ_API_KEY manquante dans .env")
        print("   Copie .env.example en .env et remplis tes clés.\n")
        sys.exit(1)

    boucle_conversation()
