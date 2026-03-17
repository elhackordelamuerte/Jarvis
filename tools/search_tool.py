"""
Recherche web via DuckDuckGo HTML scraping (sans API key).
"""
import requests
from bs4 import BeautifulSoup


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux aarch64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}


def rechercher(requete: str, nb_resultats: int = 3) -> str:
    """
    Effectue une recherche DuckDuckGo et retourne un résumé textuel.
    """
    if not requete.strip():
        return "Requête vide."

    try:
        url = f"https://html.duckduckgo.com/html/?q={requests.utils.quote(requete)}"
        resp = requests.get(url, headers=HEADERS, timeout=10)
        resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "lxml")
        resultats = soup.select(".result__snippet")

        if not resultats:
            return f"Aucun résultat trouvé pour : {requete}"

        extraits = []
        for i, r in enumerate(resultats[:nb_resultats]):
            texte = r.get_text(separator=" ").strip()
            if texte:
                extraits.append(f"{i+1}. {texte}")

        return "\n".join(extraits) if extraits else "Aucun extrait disponible."

    except requests.exceptions.Timeout:
        return "Erreur : la recherche a expiré (timeout)."
    except Exception as e:
        return f"Erreur lors de la recherche : {e}"
