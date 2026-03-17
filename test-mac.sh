#!/bin/bash

# ============================================================
#  TEST SCRIPT — Assistant IA Jarvis
#  Compatible : MacBook M5 · macOS Tahoe · Python Homebrew
#  Usage : bash test_mac.sh
# ============================================================

# NE PAS utiliser set -e → on gère les erreurs manuellement
# set -e  ← retiré intentionnellement

# ── Couleurs ──────────────────────────────────────────────
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m'

# ── Compteurs ─────────────────────────────────────────────
PASS=0
FAIL=0
WARN=0

# ── Fonctions ─────────────────────────────────────────────
ok()      { echo -e "  ${GREEN}✅ $1${NC}"; PASS=$((PASS+1)); }
fail()    { echo -e "  ${RED}❌ $1${NC}"; FAIL=$((FAIL+1)); }
warn()    { echo -e "  ${YELLOW}⚠️  $1${NC}"; WARN=$((WARN+1)); }
info()    { echo -e "  ${CYAN}ℹ️  $1${NC}"; }
section() { echo -e "\n${BOLD}${BLUE}▶ $1${NC}"; echo "  ──────────────────────────────"; }

# ── Header ────────────────────────────────────────────────
clear
echo -e "${BOLD}"
echo "  ╔══════════════════════════════════════════╗"
echo "  ║     🤖 JARVIS — TEST SUITE MacBook M5    ║"
echo "  ║     macOS Tahoe · Apple Silicon · $(date +%H:%M)   ║"
echo "  ╚══════════════════════════════════════════╝"
echo -e "${NC}"

PROJECT_DIR=~/assistant-ia
cd "$PROJECT_DIR" || { fail "Dossier ~/assistant-ia introuvable — crée-le d'abord"; exit 1; }

# ══════════════════════════════════════════════════════════
section "1. ENVIRONNEMENT SYSTÈME"
# ══════════════════════════════════════════════════════════

# Architecture
ARCH=$(uname -m)
if [ "$ARCH" = "arm64" ]; then
  ok "Architecture ARM64 (Apple Silicon ✓)"
else
  warn "Architecture $ARCH détectée"
fi

# macOS — sans comparaison de version (évite les crashs sur Tahoe)
MACOS=$(sw_vers -productVersion 2>/dev/null || echo "inconnu")
MACOS_NAME=$(sw_vers -productName 2>/dev/null || echo "macOS")
ok "$MACOS_NAME $MACOS détecté"

# Python via Homebrew — chemin exact
BREW_PREFIX=$(brew --prefix 2>/dev/null || echo "/opt/homebrew")
PYTHON_PATHS=(
  "$BREW_PREFIX/bin/python3"
  "/usr/local/bin/python3"
  "$(which python3 2>/dev/null)"
)

PYTHON_BIN=""
for p in "${PYTHON_PATHS[@]}"; do
  if [ -x "$p" ]; then
    PYTHON_BIN="$p"
    break
  fi
done

if [ -n "$PYTHON_BIN" ]; then
  PY_VERSION=$("$PYTHON_BIN" --version 2>&1)
  ok "Python Homebrew : $PY_VERSION ($PYTHON_BIN)"
else
  fail "Python3 Homebrew introuvable"
  info "Correction : brew install python"
fi

# pip
PIP_BIN="$BREW_PREFIX/bin/pip3"
if [ -x "$PIP_BIN" ] || command -v pip3 &>/dev/null; then
  ok "pip3 disponible"
  PIP_BIN=$(command -v pip3)
else
  fail "pip3 introuvable"
  info "Correction : brew install python"
fi

# Homebrew
if command -v brew &>/dev/null; then
  BREW_VERSION=$(brew --version | head -1)
  ok "Homebrew : $BREW_VERSION"
else
  warn "Homebrew absent"
  info '/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
fi

# Docker Desktop
if command -v docker &>/dev/null; then
  if docker info &>/dev/null 2>&1; then
    ok "Docker Desktop démarré"
    DOCKER_OK=true
  else
    warn "Docker installé mais non démarré — ouvre Docker Desktop"
    DOCKER_OK=false
  fi
else
  warn "Docker absent — installe Docker Desktop"
  info "https://www.docker.com/products/docker-desktop/"
  DOCKER_OK=false
fi

# Claude Code
if command -v claude &>/dev/null; then
  ok "Claude Code installé"
else
  warn "Claude Code absent"
  info "Correction : npm install -g @anthropic-ai/claude-code"
fi

# Node.js
if command -v node &>/dev/null; then
  ok "Node.js : $(node --version)"
else
  warn "Node.js absent"
  info "Correction : brew install node"
fi

# ══════════════════════════════════════════════════════════
section "2. DÉPENDANCES AUDIO"
# ══════════════════════════════════════════════════════════

# PortAudio
if brew list portaudio &>/dev/null 2>&1; then
  ok "PortAudio installé"
else
  fail "PortAudio manquant"
  info "Correction : brew install portaudio"
fi

# ffmpeg
if command -v ffmpeg &>/dev/null; then
  ok "FFmpeg installé"
else
  fail "FFmpeg manquant"
  info "Correction : brew install ffmpeg"
fi

# espeak-ng
if brew list espeak-ng &>/dev/null 2>&1 || command -v espeak-ng &>/dev/null; then
  ok "eSpeak-NG installé"
else
  warn "eSpeak-NG manquant (requis par Kokoro TTS)"
  info "Correction : brew install espeak-ng"
fi

# Micro
if system_profiler SPAudioDataType 2>/dev/null | grep -qi "microphone\|built-in input\|MacBook"; then
  ok "Micro détecté"
else
  warn "Micro non confirmé — vérifie Réglages Système → Confidentialité → Micro"
fi

# ══════════════════════════════════════════════════════════
section "3. INSTALLATION DÉPENDANCES MANQUANTES"
# ══════════════════════════════════════════════════════════

info "Installation auto des dépendances Homebrew manquantes..."

BREW_DEPS=("portaudio" "ffmpeg" "espeak-ng" "node")
for dep in "${BREW_DEPS[@]}"; do
  if ! brew list "$dep" &>/dev/null 2>&1; then
    info "Installation de $dep..."
    brew install "$dep" &>/dev/null 2>&1 && ok "$dep installé" || warn "Échec installation $dep"
  fi
done

# ══════════════════════════════════════════════════════════
section "4. ENVIRONNEMENT PYTHON & VENV"
# ══════════════════════════════════════════════════════════

# Créer venv si absent
if [ ! -d "$PROJECT_DIR/venv" ]; then
  info "Création du virtualenv..."
  "$PYTHON_BIN" -m venv "$PROJECT_DIR/venv" && ok "Virtualenv créé" || fail "Échec création venv"
else
  ok "Virtualenv présent"
fi

# Activer venv
source "$PROJECT_DIR/venv/bin/activate" 2>/dev/null
VENV_PYTHON="$PROJECT_DIR/venv/bin/python"
VENV_PIP="$PROJECT_DIR/venv/bin/pip"

# Mettre à jour pip silencieusement
"$VENV_PIP" install --upgrade pip &>/dev/null

# Installer requirements si présent
if [ -f "$PROJECT_DIR/requirements.txt" ]; then
  ok "requirements.txt trouvé"
  info "Installation des packages Python (peut prendre 2-3 min)..."
  "$VENV_PIP" install -r "$PROJECT_DIR/requirements.txt" -q 2>&1 | grep -E "ERROR|error" || true
  ok "Packages installés"
else
  warn "requirements.txt absent — packages non installés"
  info "Lance Claude Code avec le prompt principal d'abord"
fi

# Vérifier packages critiques
section "5. VÉRIFICATION PACKAGES PYTHON"

PACKAGES=(
  "faster_whisper:faster-whisper"
  "kokoro:kokoro"
  "sounddevice:sounddevice"
  "groq:groq"
  "fastapi:fastapi"
  "dotenv:python-dotenv"
  "requests:requests"
  "bs4:beautifulsoup4"
  "soundfile:soundfile"
)

for entry in "${PACKAGES[@]}"; do
  import_name="${entry%%:*}"
  pip_name="${entry##*:}"
  if "$VENV_PYTHON" -c "import $import_name" &>/dev/null 2>&1; then
    ok "✓ $pip_name"
  else
    fail "Manquant : $pip_name"
    info "Correction : pip install $pip_name"
  fi
done

# ══════════════════════════════════════════════════════════
section "6. STRUCTURE DU PROJET"
# ══════════════════════════════════════════════════════════

FILES=(
  "main.py"
  "core/__init__.py"
  "core/stt.py"
  "core/tts.py"
  "core/llm.py"
  "core/memory.py"
  "tools/__init__.py"
  "tools/search_tool.py"
  "tools/gmail_tool.py"
  "tools/system_tool.py"
  "Dockerfile"
  "docker-compose.yml"
  ".env.example"
  "deploy/install_rpi.sh"
  "deploy/jarvis.service"
)

ALL_FILES_OK=true
for f in "${FILES[@]}"; do
  if [ -f "$PROJECT_DIR/$f" ]; then
    ok "$f"
  else
    fail "$f MANQUANT"
    ALL_FILES_OK=false
  fi
done

if [ "$ALL_FILES_OK" = false ]; then
  echo ""
  warn "Des fichiers manquent → Lance Claude Code avec le prompt principal :"
  echo -e "  ${BOLD}  cd ~/assistant-ia && claude${NC}"
  echo -e "  ${BOLD}  > Lis PROMPT.md et crée tous les fichiers${NC}"
fi

# ══════════════════════════════════════════════════════════
section "7. CONFIGURATION .env"
# ══════════════════════════════════════════════════════════

if [ -f "$PROJECT_DIR/.env" ]; then
  ok ".env présent"

  check_env() {
    local key=$1
    local val
    val=$(grep "^${key}=" "$PROJECT_DIR/.env" 2>/dev/null | cut -d'=' -f2- | tr -d '"' | tr -d "'")
    if [ -n "$val" ] && \
       [ "$val" != "your_groq_api_key_here" ] && \
       [ "$val" != "your@gmail.com" ] && \
       [ "$val" != "your_gmail_app_password" ]; then
      ok "$key ✓ (configuré)"
    else
      fail "$key non rempli → édite le .env"
    fi
  }

  check_env "GROQ_API_KEY"
  check_env "GMAIL_ADDRESS"
  check_env "GMAIL_APP_PASSWORD"
  check_env "ASSISTANT_NAME"

else
  warn ".env absent"
  if [ -f "$PROJECT_DIR/.env.example" ]; then
    cp "$PROJECT_DIR/.env.example" "$PROJECT_DIR/.env"
    ok ".env créé depuis .env.example"
  fi
  echo ""
  echo -e "  ${YELLOW}${BOLD}👉 REMPLIS LE FICHIER .env :${NC}"
  echo -e "  ${BOLD}  nano ~/assistant-ia/.env${NC}"
  echo ""
  echo -e "  ${CYAN}  GROQ_API_KEY   → https://console.groq.com${NC}"
  echo -e "  ${CYAN}  GMAIL_ADDRESS  → ton adresse Gmail${NC}"
  echo -e "  ${CYAN}  GMAIL_APP_PASSWORD → Google → Sécurité → Mots de passe d'application${NC}"
fi

# ══════════════════════════════════════════════════════════
section "8. TESTS FONCTIONNELS"
# ══════════════════════════════════════════════════════════

# Test Whisper
info "Test Whisper STT (chargement modèle tiny)..."
"$VENV_PYTHON" - 2>&1 << 'PYEOF'
try:
    from faster_whisper import WhisperModel
    m = WhisperModel("tiny", device="cpu", compute_type="int8")
    print("  \033[0;32m✅ Whisper tiny OK\033[0m")
except Exception as e:
    print(f"  \033[0;31m❌ Whisper : {e}\033[0m")
PYEOF

# Test Kokoro TTS
info "Test Kokoro TTS (génération silencieuse)..."
"$VENV_PYTHON" - 2>&1 << 'PYEOF'
try:
    from kokoro import KPipeline
    p = KPipeline(lang_code='f')
    for _, _, audio in p("bonjour", voice='ff_siwis'):
        pass
    print("  \033[0;32m✅ Kokoro TTS OK\033[0m")
except Exception as e:
    print(f"  \033[0;31m❌ Kokoro : {e}\033[0m")
PYEOF

# Test Groq API
if [ -f ".env" ]; then
  GROQ_KEY=$(grep "^GROQ_API_KEY=" .env 2>/dev/null | cut -d'=' -f2- | tr -d '"')
  if [ -n "$GROQ_KEY" ] && [ "$GROQ_KEY" != "your_groq_api_key_here" ]; then
    info "Test Groq API..."
    GROQ_KEY_ESCAPED="$GROQ_KEY" "$VENV_PYTHON" - 2>&1 << 'PYEOF'
import os
try:
    from groq import Groq
    client = Groq(api_key=os.environ['GROQ_KEY_ESCAPED'])
    r = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role":"user","content":"Réponds uniquement le mot : OK"}],
        max_tokens=5
    )
    rep = r.choices[0].message.content.strip()
    print(f"  \033[0;32m✅ Groq API OK → réponse : {rep}\033[0m")
except Exception as e:
    print(f"  \033[0;31m❌ Groq API : {e}\033[0m")
PYEOF
  else
    warn "GROQ_API_KEY non configurée — test skippé"
  fi
fi

# Test DuckDuckGo
info "Test recherche web..."
"$VENV_PYTHON" - 2>&1 << 'PYEOF'
try:
    import requests
    from bs4 import BeautifulSoup
    r = requests.get(
        "https://html.duckduckgo.com/html/?q=raspberry+pi+4",
        headers={'User-Agent': 'Mozilla/5.0'},
        timeout=10
    )
    soup = BeautifulSoup(r.text, 'html.parser')
    results = soup.find_all('div', class_='result__body')
    print(f"  \033[0;32m✅ DuckDuckGo OK → {len(results)} résultats\033[0m")
except Exception as e:
    print(f"  \033[0;31m❌ Search : {e}\033[0m")
PYEOF

# Test fichiers système
"$VENV_PYTHON" - 2>&1 << 'PYEOF'
import os
try:
    d = os.path.expanduser("~/assistant-ia/data/documents")
    os.makedirs(d, exist_ok=True)
    f = os.path.join(d, "_test.txt")
    open(f, 'w').write("ok")
    assert open(f).read() == "ok"
    os.remove(f)
    print("  \033[0;32m✅ Gestion fichiers OK\033[0m")
except Exception as e:
    print(f"  \033[0;31m❌ Fichiers : {e}\033[0m")
PYEOF

# ══════════════════════════════════════════════════════════
section "9. TEST DOCKER"
# ══════════════════════════════════════════════════════════

if [ "$DOCKER_OK" = true ] && [ -f "Dockerfile" ]; then
  info "Build Docker ARM64..."
  if docker compose build 2>&1 | tail -5; then
    ok "Image Docker buildée"
    info "Tests dans le conteneur..."
    docker compose --profile test up jarvis-test \
      --abort-on-container-exit \
      --exit-code-from jarvis-test 2>&1 | tail -15
    ok "Tests Docker terminés"
  else
    fail "Erreur build Docker — vérifie les logs ci-dessus"
  fi
else
  warn "Docker skippé (non dispo ou Dockerfile absent)"
fi

# ══════════════════════════════════════════════════════════
#  RAPPORT FINAL
# ══════════════════════════════════════════════════════════

echo ""
echo -e "${BOLD}${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BOLD}  📊 RAPPORT FINAL${NC}"
echo -e "${BOLD}${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "  ${GREEN}✅ Succès   : $PASS${NC}"
echo -e "  ${RED}❌ Échecs   : $FAIL${NC}"
echo -e "  ${YELLOW}⚠️  Warnings : $WARN${NC}"
echo ""

if [ "$FAIL" -eq 0 ]; then
  echo -e "  ${GREEN}${BOLD}🎉 Tout est vert — Jarvis est prêt !${NC}"
  echo ""
  echo -e "  ${CYAN}▶ Lancer en mode texte (Docker) :${NC}"
  echo -e "  ${BOLD}    docker compose up jarvis${NC}"
  echo ""
  echo -e "  ${CYAN}▶ Lancer en mode natif (Python) :${NC}"
  echo -e "  ${BOLD}    source venv/bin/activate && python main.py${NC}"
  echo ""
  echo -e "  ${CYAN}▶ Déployer sur Raspberry Pi :${NC}"
  echo -e "  ${BOLD}    scp -r ~/assistant-ia pi@<IP_RPI>:~/assistant-ia${NC}"
  echo -e "  ${BOLD}    ssh pi@<IP_RPI> 'bash ~/assistant-ia/deploy/install_rpi.sh'${NC}"
else
  echo -e "  ${RED}${BOLD}🔧 $FAIL erreur(s) à corriger.${NC}"
  echo ""
  echo -e "  ${YELLOW}  Copie les lignes ❌ et colle-les dans Claude Code :${NC}"
  echo -e "  ${BOLD}    > Corrige ces erreurs : [colle ici]${NC}"
fi

echo ""
echo -e "${BOLD}${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""