#!/bin/bash
# ============================================================
# install_rpi.sh — Déploiement natif Jarvis sur Raspberry Pi 4
# ============================================================

set -e

# Couleurs
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

ok()   { echo -e "${GREEN}✅ $1${NC}"; }
warn() { echo -e "${YELLOW}⚠️  $1${NC}"; }
err()  { echo -e "${RED}❌ $1${NC}"; exit 1; }
info() { echo -e "${BLUE}ℹ️  $1${NC}"; }

echo ""
echo "=============================================="
echo "  🤖 Installation Jarvis sur Raspberry Pi 4"
echo "=============================================="
echo ""

# --- Vérification architecture ---
ARCH=$(uname -m)
if [ "$ARCH" != "aarch64" ]; then
    err "Ce script est conçu pour Raspberry Pi (aarch64). Détecté : $ARCH"
fi
ok "Architecture ARM64 détectée : $ARCH"

# --- Vérification utilisateur ---
INSTALL_DIR="$HOME/assistant-ia"
info "Dossier d'installation : $INSTALL_DIR"

# --- Mise à jour système ---
info "Mise à jour du système (apt update & upgrade)..."
sudo apt-get update -q
sudo apt-get upgrade -y -q
ok "Système mis à jour"

# --- Dépendances système ---
info "Installation des dépendances système..."
sudo apt-get install -y -q \
    portaudio19-dev \
    libportaudio2 \
    libportaudiocpp0 \
    ffmpeg \
    libavformat-dev \
    libavcodec-dev \
    libavdevice-dev \
    libavutil-dev \
    libavfilter-dev \
    libswscale-dev \
    libswresample-dev \
    espeak-ng \
    libespeak-ng1 \
    tesseract-ocr \
    tesseract-ocr-fra \
    python3.12 \
    python3.12-venv \
    python3-pip \
    git \
    alsa-utils \
    pulseaudio \
    curl \
    wget
ok "Dépendances système installées"

# --- Copier/Cloner le projet ---
if [ -d "$INSTALL_DIR" ]; then
    warn "Le dossier $INSTALL_DIR existe déjà. Mise à jour..."
    cd "$INSTALL_DIR"
    if [ -d ".git" ]; then
        git pull
        ok "Dépôt git mis à jour"
    fi
else
    info "Création du dossier $INSTALL_DIR..."
    mkdir -p "$INSTALL_DIR"
    ok "Dossier créé : $INSTALL_DIR"
fi

cd "$INSTALL_DIR"

# --- Vérification du .env ---
if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        cp .env.example .env
    fi
    echo ""
    err "Fichier .env manquant !
   1. Édite le fichier .env :
      nano $INSTALL_DIR/.env
   2. Remplis GROQ_API_KEY (et optionnellement GMAIL_*)
   3. Relance ce script : bash $INSTALL_DIR/deploy/install_rpi.sh"
fi
ok "Fichier .env présent"

# --- Environnement virtuel Python ---
if [ ! -d "venv" ]; then
    info "Création de l'environnement virtuel Python 3.12..."
    python3.12 -m venv venv
    ok "Venv créé"
fi

info "Activation du venv et installation des dépendances Python..."
source venv/bin/activate
pip install --upgrade pip -q
pip install -r requirements.txt -q
ok "Dépendances Python installées"

# --- Dossiers data ---
mkdir -p data/documents logs
ok "Dossiers data/ et logs/ créés"

# --- Lancement des tests ---
info "Lancement des tests..."
echo ""
if python -m pytest tests/ -v --tb=short 2>&1; then
    ok "Tous les tests sont passés !"
else
    warn "Certains tests ont échoué. Vérifie le .env et la connexion réseau."
fi

echo ""

# --- Installation service systemd ---
read -p "Installer le service systemd (démarrage auto) ? [o/N] " INSTALL_SERVICE
if [[ "$INSTALL_SERVICE" =~ ^[oO]$ ]]; then
    SERVICE_FILE="/etc/systemd/system/jarvis.service"
    sudo cp deploy/jarvis.service "$SERVICE_FILE"
    # Adapter le chemin utilisateur
    sudo sed -i "s|/home/pi|$HOME|g" "$SERVICE_FILE"
    sudo systemctl daemon-reload
    sudo systemctl enable jarvis
    ok "Service systemd installé et activé"
    info "Commandes utiles :"
    echo "  sudo systemctl start jarvis    ← démarrer"
    echo "  sudo systemctl status jarvis   ← statut"
    echo "  journalctl -u jarvis -f        ← logs en direct"
fi

# --- Mise à jour service systemd pour server.py ---
if systemctl is-active --quiet jarvis 2>/dev/null; then
    SERVICE_FILE="/etc/systemd/system/jarvis.service"
    if [ -f "$SERVICE_FILE" ]; then
        sudo sed -i 's|ExecStart=.*main\.py|ExecStart='"$HOME"'/assistant-ia/venv/bin/python '"$HOME"'/assistant-ia/server.py|g' "$SERVICE_FILE"
        sudo systemctl daemon-reload
        sudo systemctl restart jarvis
        ok "Service jarvis mis à jour pour lancer server.py"
    fi
fi

# Récupérer l'IP locale
RPI_IP=$(hostname -I | awk '{print $1}')

# --- Résumé final ---
echo ""
echo "=============================================="
echo -e "${GREEN}  ✅ Installation terminée !${NC}"
echo "=============================================="
echo ""
echo "  Pour lancer Jarvis manuellement :"
echo "  cd $INSTALL_DIR"
echo "  source venv/bin/activate"
echo "  python server.py"
echo ""
echo "  Dashboard disponible sur :"
echo -e "  ${BLUE}http://${RPI_IP}:5000${NC}"
echo ""
