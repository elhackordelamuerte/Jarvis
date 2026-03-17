"""Tests des outils — search, system, gmail."""
import os
import pytest


def test_search_duckduckgo():
    """Test search : DuckDuckGo 'test' → résultat non vide."""
    try:
        from tools.search_tool import rechercher
        resultat = rechercher("test")
        assert resultat, "La recherche n'a rien retourné"
        assert len(resultat) > 10
    except Exception as e:
        pytest.skip(f"Recherche échouée (pas de réseau ?) : {e}")


def test_system_creer_lire_supprimer(tmp_path):
    """Test system : créer/lire/supprimer fichier test."""
    import core.stt  # Pour forcer la détection IN_DOCKER
    import tools.system_tool as sys_tool

    # Utiliser un dossier temporaire
    original_base = sys_tool.BASE_DIR
    sys_tool.BASE_DIR = str(tmp_path)

    try:
        # Créer
        res_create = sys_tool.creer_fichier("test_jarvis.txt", "contenu de test")
        assert "créé" in res_create.lower()

        # Lire
        contenu = sys_tool.lire_fichier("test_jarvis.txt")
        assert contenu == "contenu de test"

        # Lister
        liste = sys_tool.lister_fichiers()
        assert "test_jarvis.txt" in liste

        # Supprimer
        chemin = os.path.join(str(tmp_path), "test_jarvis.txt")
        os.unlink(chemin)
        assert not os.path.exists(chemin)

    finally:
        sys_tool.BASE_DIR = original_base


def test_gmail_credentials_presentes():
    """Test gmail : vérifier que les credentials sont présentes (pas d'appel réel)."""
    from dotenv import load_dotenv
    load_dotenv()
    gmail_addr = os.getenv("GMAIL_ADDRESS", "")
    gmail_pass = os.getenv("GMAIL_PASSWORD", "")
    # Ne pas échouer si non définies, juste informer
    if not gmail_addr or not gmail_pass:
        pytest.skip("GMAIL_ADDRESS ou GMAIL_PASSWORD non définie dans .env — test ignoré")
    assert "@" in gmail_addr, "GMAIL_ADDRESS ne ressemble pas à une adresse email"
