"""
Gmail — Lecture (IMAP) et envoi (SMTP SSL port 465).
"""
import os
import smtplib
import imaplib
import email
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import decode_header
from dotenv import load_dotenv

load_dotenv()

GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS", "")
GMAIL_PASSWORD = os.getenv("GMAIL_PASSWORD", "")


def _decoder_entete(valeur) -> str:
    """Décode les en-têtes email encodés."""
    if not valeur:
        return ""
    parties = decode_header(valeur)
    resultat = []
    for partie, encodage in parties:
        if isinstance(partie, bytes):
            resultat.append(partie.decode(encodage or "utf-8", errors="replace"))
        else:
            resultat.append(partie)
    return "".join(resultat)


def lire_mails(nb: int = 5) -> str:
    """
    Lit les nb derniers mails de la boîte Gmail.
    Retourne un résumé textuel.
    """
    if not GMAIL_ADDRESS or not GMAIL_PASSWORD:
        return "Erreur : GMAIL_ADDRESS ou GMAIL_PASSWORD manquant dans .env"

    try:
        imap = imaplib.IMAP4_SSL("imap.gmail.com", 993)
        imap.login(GMAIL_ADDRESS, GMAIL_PASSWORD)
        imap.select("INBOX")

        _, ids = imap.search(None, "ALL")
        liste_ids = ids[0].split()
        derniers = liste_ids[-nb:] if len(liste_ids) >= nb else liste_ids

        mails = []
        for mail_id in reversed(derniers):
            _, data = imap.fetch(mail_id, "(RFC822)")
            msg = email.message_from_bytes(data[0][1])
            expediteur = _decoder_entete(msg.get("From", ""))
            sujet = _decoder_entete(msg.get("Subject", "(sans sujet)"))
            date = msg.get("Date", "")
            mails.append(f"De : {expediteur}\nSujet : {sujet}\nDate : {date}")

        imap.logout()
        return "\n---\n".join(mails) if mails else "Boîte vide."

    except imaplib.IMAP4.error as e:
        return f"Erreur IMAP (credentials invalides ?) : {e}"
    except Exception as e:
        return f"Erreur lecture mails : {e}"


def envoyer_mail(destinataire: str, sujet: str, corps: str) -> str:
    """
    Envoie un mail via SMTP SSL (port 465).
    Retourne un message de confirmation ou d'erreur.
    """
    if not GMAIL_ADDRESS or not GMAIL_PASSWORD:
        return "Erreur : GMAIL_ADDRESS ou GMAIL_PASSWORD manquant dans .env"

    if not destinataire or "@" not in destinataire:
        return "Erreur : adresse destinataire invalide."

    try:
        msg = MIMEMultipart()
        msg["From"] = GMAIL_ADDRESS
        msg["To"] = destinataire
        msg["Subject"] = sujet
        msg.attach(MIMEText(corps, "plain", "utf-8"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as serveur:
            serveur.login(GMAIL_ADDRESS, GMAIL_PASSWORD)
            serveur.sendmail(GMAIL_ADDRESS, destinataire, msg.as_string())

        return f"Mail envoyé à {destinataire} avec le sujet '{sujet}'."

    except smtplib.SMTPAuthenticationError:
        return "Erreur d'authentification SMTP. Vérifie ton mot de passe d'application Gmail."
    except Exception as e:
        return f"Erreur envoi mail : {e}"
