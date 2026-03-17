Excellente approche ! Docker sur Mac pour dev/test, puis déploiement natif sur RPi. Voici le prompt mis à jour :

---

# 🤖 PROMPT CLAUDE CODE V2 — DOCKER + DÉPLOIEMENT RPi

```
Tu es un ingénieur senior DevOps. Ta mission : créer un assistant IA vocal 
complet, d'abord conteneurisé via Docker (pour dev/test sur MacBook), 
puis déployable nativement sur Raspberry Pi 4.
Lance-toi immédiatement. Pose des questions UNIQUEMENT si c'est bloquant.

---

## CONTEXTE IMPORTANT

- Développement & tests : MacBook (Apple Silicon M1/M2/M3 — architecture ARM64)
- Production cible : Raspberry Pi 4 — Raspberry Pi OS 64-bit (aussi ARM64)
- Docker est utilisé UNIQUEMENT pour dev/test sur Mac
- Sur RPi : déploiement natif (pas de Docker, trop lourd)
- Bonne nouvelle : Mac M1+ et RPi4 sont tous les deux ARM64 → 
  les images Docker seront compatibles nativement

---

## OBJECTIF MVP

Un assistant vocal en français qui :
1. Écoute via micro → transcrit (STT)
2. Réfléchit via Groq API (LLM)
3. Répond à voix haute (TTS)
4. Peut chercher sur le web, lire/envoyer des mails Gmail, gérer des fichiers

---

## STACK TECHNIQUE IMPOSÉE

| Composant | Technologie |
|-----------|-------------|
| STT | faster-whisper (modèle "tiny", CPU, int8) |
| TTS | Kokoro-82M via kokoro>=0.9.4, voix ff_siwis |
| LLM | Groq API — llama-3.1-8b-instant |
| Recherche web | DuckDuckGo HTML scraping (sans API key) |
| Gmail | SMTP SSL port 465 + IMAP |
| Audio I/O | sounddevice + pyaudio |
| Mémoire | JSON local (20 derniers échanges) |
| Env vars | python-dotenv (.env) |

---

## STRUCTURE COMPLÈTE DU PROJET

```
~/assistant-ia/
├── .env.example
├── .env                   ← jamais commité
├── .gitignore
├── requirements.txt
│
├── Dockerfile             ← image ARM64, base python:3.11-slim
├── docker-compose.yml     ← orchestration + volumes + audio
├── .dockerignore
│
├── main.py
├── core/
│   ├── __init__.py
│   ├── stt.py
│   ├── tts.py
│   ├── llm.py
│   └── memory.py
├── tools/
│   ├── __init__.py
│   ├── search_tool.py
│   ├── gmail_tool.py
│   └── system_tool.py
├── tests/
│   ├── test_stt.py
│   ├── test_tts.py
│   ├── test_llm.py
│   └── test_tools.py
│
├── deploy/
│   ├── install_rpi.sh     ← script déploiement natif RPi (apt + pip)
│   ├── jarvis.service     ← service systemd pour RPi
│   └── README_deploy.md   ← guide étape par étape pour le RPi
│
└── data/
    └── memory.json        ← persisté via volume Docker
```

---

## FICHIERS DOCKER

### Dockerfile
```dockerfile
# Base ARM64 compatible Mac M1+ et Raspberry Pi 4
FROM --platform=linux/arm64 python:3.11-slim

# Variables d'environnement
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV DEBIAN_FRONTEND=noninteractive

# Dépendances système audio + utilitaires
RUN apt-get update && apt-get install -y \
    portaudio19-dev \
    libportaudio2 \
    libportaudiocpp0 \
    ffmpeg \
    espeak-ng \
    libespeak-ng1 \
    tesseract-ocr \
    tesseract-ocr-fra \
    alsa-utils \
    pulseaudio \
    wget curl git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Installer dépendances Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copier le code
COPY . .

# Créer dossier data
RUN mkdir -p /app/data /app/data/documents

# Point d'entrée
CMD ["python", "main.py"]
```

### docker-compose.yml
```yaml
version: '3.8'

services:
  jarvis:
    build:
      context: .
      dockerfile: Dockerfile
      platforms:
        - linux/arm64
    container_name: jarvis-assistant
    
    # Variables d'environnement depuis .env
    env_file:
      - .env
    
    # Accès au micro et aux hauts-parleurs Mac
    # Sur Mac : nécessite SoX ou PulseAudio bridge
    devices:
      - /dev/snd:/dev/snd
    
    # Accès audio sur Mac via host network
    network_mode: host
    
    # Volumes persistants
    volumes:
      - ./data:/app/data          # mémoire + documents
      - ./logs:/app/logs          # logs
    
    # Redémarrage automatique
    restart: unless-stopped
    
    # Mode interactif pour le micro
    stdin_open: true
    tty: true

  # Service de test (lance les tests puis s'arrête)
  jarvis-test:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: jarvis-test
    env_file:
      - .env
    volumes:
      - ./data:/app/data
    command: python -m pytest tests/ -v --tb=short
    profiles:
      - test
```

### .dockerignore
```
.env
.git
__pycache__
*.pyc
*.pyo
logs/
data/memory.json
venv/
.venv/
```

---

## NOTE IMPORTANTE SUR L'AUDIO DANS DOCKER (MAC)

Sur Mac, Docker ne peut pas accéder directement au micro/speaker.
Implémenter ce fallback dans core/stt.py et core/tts.py :

```python
# Détecter si on est dans Docker
import os
IN_DOCKER = os.path.exists('/.dockerenv')

# Si Docker → mode texte (input() au lieu du micro)
# Si natif → mode vocal (sounddevice)
```

Donc en mode Docker sur Mac :
- STT → input() clavier au lieu du micro (pour tester la logique)
- TTS → print() au lieu de jouer le son + sauvegarder en .wav dans /app/data/

Afficher clairement au démarrage :
```
🐳 Mode Docker détecté → Interface TEXTE (micro/speaker simulés)
🎤 Mode natif détecté → Interface VOCALE complète
```

---

## CONTENU DE CHAQUE FICHIER PYTHON

### core/stt.py
```python
# Singleton WhisperModel
# Si IN_DOCKER : ecouter() → input("Vous : ") retourne le texte directement
# Si natif : sounddevice.rec() → faster-whisper transcription
# Fonction publique : transcrire_depuis_micro() -> str
```

### core/tts.py
```python
# Singleton KPipeline Kokoro lang_code='f' voice='ff_siwis'
# Si IN_DOCKER : parler(texte) → print(f"🤖 Jarvis : {texte}") 
#                              + sauvegarder WAV dans /app/data/last_response.wav
# Si natif : sounddevice.play() à 24000 Hz
# Découper les textes longs par phrases pour éviter les coupures
```

### core/llm.py
Identique à la version précédente avec ce SYSTEM_PROMPT exact :
```
Tu es Jarvis, assistant IA vocal personnel tournant sur Raspberry Pi 4.
Réponds TOUJOURS en français. Sois concis (2-3 phrases max pour les réponses 
vocales). Pour utiliser un outil, utilise EXACTEMENT ce format :
[OUTIL:nom_outil:paramètre]

Outils disponibles :
- [OUTIL:search:ta requête] → recherche web
- [OUTIL:gmail_lire:] → lire les 5 derniers mails
- [OUTIL:gmail_envoyer:email@dest.com|Sujet|Corps] → envoyer mail
- [OUTIL:fichier_créer:nom.txt|contenu] → créer fichier
- [OUTIL:fichier_lire:nom.txt] → lire fichier
- [OUTIL:fichiers_liste:] → lister fichiers
- [OUTIL:image_dl:https://url.jpg|nom.jpg] → télécharger image
```

### core/memory.py
- Chemin : /app/data/memory.json (dans Docker) ou ~/assistant-ia/data/memory.json
- Détecter automatiquement selon IN_DOCKER
- MAX_HISTORY = 20

### tools/ (search, gmail, system)
Identiques à la version précédente. 
Pour system_tool.py : BASE_DIR = /app/data/documents si Docker, 
sinon ~/Documents/assistant

---

## FICHIERS DE DÉPLOIEMENT RPi

### deploy/install_rpi.sh
Script bash complet qui :
1. Vérifie qu'on est bien sur un RPi (uname -m = aarch64)
2. sudo apt update && upgrade
3. Installe toutes les dépendances apt :
   portaudio19-dev libportaudio2 ffmpeg espeak-ng libespeak-ng1
   tesseract-ocr tesseract-ocr-fra python3-pip python3-venv git
4. Clone ou copie le projet dans ~/assistant-ia
5. Crée venv et installe requirements.txt
6. Vérifie présence du .env (sinon STOP avec instructions)
7. Lance les tests
8. Installe le service systemd si demandé
9. Affiche résumé coloré ✅/❌

### deploy/jarvis.service
```ini
[Unit]
Description=Jarvis Assistant IA Vocal
After=network.target sound.target pulseaudio.service

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/assistant-ia
ExecStart=/home/pi/assistant-ia/venv/bin/python main.py
Restart=on-failure
RestartSec=5
StandardOutput=journal
StandardError=journal
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
```

### deploy/README_deploy.md
Guide complet avec ces sections :
1. Prérequis (RPi 4, 4GB+ RAM, RPi OS 64-bit, micro USB)
2. Étape 1 : Copier le projet sur le RPi (via scp ou git clone)
   ```bash
   scp -r ~/assistant-ia pi@<IP_DU_RPI>:~/
   # OU
   git clone <ton_repo> ~/assistant-ia
   ```
3. Étape 2 : Configurer le .env
4. Étape 3 : Lancer install_rpi.sh
5. Étape 4 : Tester manuellement
6. Étape 5 : Activer le service systemd
7. Dépannage audio (aplay -l, arecord -l, alsamixer)
8. Commandes utiles (journalctl, systemctl status jarvis)

---

## TESTS

### tests/test_stt.py
- Test 1 : Import et chargement Whisper sans erreur
- Test 2 : En mode Docker → vérifier que input() est utilisé
- Test 3 : Transcription d'un WAV de silence de 1 seconde

### tests/test_tts.py
- Test 1 : Import et chargement Kokoro sans erreur
- Test 2 : Génération audio "test" sans jouer le son
- Test 3 : En mode Docker → vérifier sauvegarde WAV

### tests/test_llm.py
- Test 1 : GROQ_API_KEY présente dans env
- Test 2 : Appel API réel "Réponds juste : OK" → non vide
- Test 3 : Parser [OUTIL:search:météo] → outil=search, param=météo

### tests/test_tools.py
- Test search : DuckDuckGo "test" → résultat non vide
- Test system : créer/lire/supprimer fichier test
- Test gmail : credentials présentes (pas d'appel réel)

---

## ORDRE D'EXÉCUTION ATTENDU

1. Créer tous les fichiers dans ~/assistant-ia/
2. Vérifier présence de .env → sinon copier .env.example + STOP avec :
   ```
   ⚠️  Remplis ~/assistant-ia/.env avec tes clés, puis :
   docker compose --profile test up    ← pour lancer les tests
   docker compose up                   ← pour lancer Jarvis
   ```
3. Si .env présent → builder l'image Docker :
   docker compose build
4. Lancer les tests :
   docker compose --profile test up jarvis-test
5. Afficher résumé tests
6. Si tests OK → lancer :
   docker compose up jarvis
7. Afficher les commandes de déploiement RPi

---

## CONTRAINTES ABSOLUES

- Tout est GRATUIT, pas de services payants
- Compatible ARM64 (Mac M1/M2/M3 ET Raspberry Pi 4)
- Pas de Docker sur RPi (deploy natif uniquement)
- Python 3.11 uniquement
- Chaque fonction : try/except avec message clair
- Singletons pour Whisper et Kokoro (chargement unique)
- .env jamais commité
- Mode Docker = interface texte (fallback audio)
- Mode natif = interface vocale complète

---

## QUESTIONS AUTORISÉES EN COURS DE ROUTE

- Mon prénom / nom de l'assistant
- Architecture Mac (M1/M2/M3 ou Intel) si pas ARM64
- Chemin d'installation personnalisé
- Doute sur compatibilité dépendance ARM64

Lance-toi maintenant. Crée les fichiers dans l'ordre.
Commence par la structure, puis Dockerfile, puis le code Python.
```

---

## 🗺️ Workflow résumé une fois le prompt lancé

```
MacBook (Claude Code)
      ↓ génère tout
~/assistant-ia/ créé
      ↓
docker compose build    ← test sur Mac en mode texte
      ↓
docker compose --profile test up   ← tests automatiques
      ↓ tout est vert ✅
scp ou git clone → Raspberry Pi
      ↓
bash deploy/install_rpi.sh   ← déploiement natif
      ↓
🎤 Jarvis répond à voix haute sur le RPi 🔊
```

**Copie tout le bloc entre les 3 backticks dans Claude Code et c'est parti ! 🚀**
