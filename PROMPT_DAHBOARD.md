---

# 🖥️ PROMPT CLAUDE CODE — DASHBOARD & CRM

```
En continuité du projet ~/assistant-ia déjà créé, ajoute un dashboard 
web complet en HTML/CSS/JS vanilla. Lance-toi immédiatement.

---

## OBJECTIF

Une interface web locale accessible sur http://localhost:5000 qui permet 
de contrôler Jarvis textuellement, lancer les tests, tester le micro et 
le TTS, et surveiller l'état du système. Tout doit fonctionner avec le 
backend FastAPI déjà en place.

---

## NOUVEAUX FICHIERS À CRÉER

```
~/assistant-ia/
├── dashboard/
│   ├── index.html          ← app complète single-file
│   ├── api.js              ← client HTTP vers FastAPI
│   └── style.css           ← design system cohérent
├── api/
│   ├── __init__.py
│   ├── routes_chat.py      ← POST /api/chat
│   ├── routes_tests.py     ← GET/POST /api/tests
│   ├── routes_audio.py     ← POST /api/mic/start, /api/tts/generate
│   ├── routes_system.py    ← GET /api/status, /api/logs, /api/memory
│   └── routes_files.py     ← GET/POST/DELETE /api/files
└── server.py               ← point d'entrée FastAPI avec static files
```

---

## BACKEND — server.py

FastAPI qui :
1. Sert le dashboard sur GET / → renvoie dashboard/index.html
2. Monte dashboard/ comme fichiers statiques sur /static
3. Inclut tous les routers du dossier api/
4. Lance sur host=0.0.0.0 port=5000
5. Active CORS pour localhost
6. Endpoint GET /api/status → retourne :
   {
     "status": "online",
     "model": "llama-3.1-8b-instant",
     "mode": "docker" ou "native",
     "memory_count": nb de messages en mémoire,
     "uptime_seconds": secondes depuis démarrage
   }

---

## ROUTES API

### routes_chat.py
POST /api/chat
- Body : { "message": "texte utilisateur" }
- Utilise core/llm.py + core/memory.py
- Détecte et exécute les [OUTIL:x:y] via les tools/
- Retourne : { "response": "...", "tool_used": "search"|null, "duration_ms": 450 }

### routes_tests.py
GET /api/tests
- Retourne le dernier résultat de chaque test :
  { "tests": [{ "name": "Whisper STT", "status": "ok"|"fail"|"idle", "duration_ms": 1200, "message": "..." }] }

POST /api/tests/run
- Lance tous les tests de tests/ en subprocess
- Stream les résultats en Server-Sent Events (SSE)
- Format SSE : data: {"test": "Whisper STT", "status": "ok", "duration_ms": 1200}

POST /api/tests/run/{test_name}
- Lance un test spécifique (ex: "whisper", "tts", "llm", "tools")

### routes_audio.py
POST /api/mic/start
- Body : { "duration": 5 }
- Démarre l'enregistrement via core/stt.py
- En mode Docker : retourne message d'erreur clair avec instruction
- En mode natif : enregistre, transcrit, retourne { "transcript": "...", "duration_ms": 5200 }

POST /api/tts/generate
- Body : { "text": "Bonjour Jarvis", "voice": "ff_siwis" }
- Génère audio via core/tts.py
- Sauvegarde dans data/tts_preview.wav
- Retourne { "file": "/api/audio/tts_preview.wav", "duration_ms": 800 }

GET /api/audio/{filename}
- Sert les fichiers WAV depuis data/

### routes_system.py
GET /api/logs?lines=50
- Retourne les N dernières lignes de logs (journalctl si RPi, fichier sinon)
- Retourne : { "logs": ["[19:05:12] Jarvis démarré...", ...] }

GET /api/memory
- Retourne le contenu de data/memory.json
- Retourne : { "messages": [...], "count": 3 }

DELETE /api/memory
- Vide data/memory.json

### routes_files.py
GET /api/files
- Liste data/documents/
- Retourne : { "files": [{ "name": "notes.txt", "size": 1024, "modified": "..." }] }

POST /api/files
- Body : { "name": "notes.txt", "content": "..." }
- Crée ou écrase le fichier

GET /api/files/{name}
- Retourne le contenu du fichier

DELETE /api/files/{name}
- Supprime le fichier

---

## FRONTEND — dashboard/index.html

Single-file HTML/CSS/JS vanilla. Design sobre et professionnel.
Pas de framework. Pas de dépendances CDN. Tout inline.

### Layout général
- Topbar fixe : logo "Jarvis", badge statut (vert/rouge), modèle actif, horloge, bouton arrêt
- Sidebar gauche (200px) : navigation 5 onglets
- Zone principale : contenu de l'onglet actif
- Palette : fond blanc/gris clair, texte sombre, accents en #1D9E75 (vert) et #378ADD (bleu)
- Fonts : system-ui, sans-serif
- Entièrement responsive (fonctionne aussi sur tablette)

### Onglet 1 — Dashboard
- 4 metric cards : Statut LLM / Conversations / Mémoire utilisée / Tests
- 3 cards en ligne :
  - Accès rapide : boutons "Déployer sur RPi", "Vider la mémoire", "Voir les fichiers"
  - Dernières actions : liste des 5 derniers échanges avec heure
  - Ressources : barres CPU/RAM/Disque (depuis /api/status)
- Auto-refresh toutes les 10s via fetch /api/status

### Onglet 2 — Chat IA
- Zone de messages avec bulles (user à droite, IA à gauche)
- Indicateur "Jarvis réfléchit..." pendant l'appel API
- Afficher l'outil utilisé si tool_used !== null (badge "Search" / "Gmail" etc.)
- Input texte + bouton Envoyer + suggestion de commandes rapides :
  - "Cherche la météo à Paris"
  - "Liste mes fichiers"
  - "Lis mes 3 derniers mails"
  - "Crée un fichier notes.txt avec 'réunion demain'"
- Historique scrollable, auto-scroll vers le bas
- Shortcut : Enter pour envoyer

### Onglet 3 — Tests
- Liste de tous les tests avec icône statut (✅ ❌ ⏳ 🔵 idle)
- Bouton "Lancer tous" → SSE streaming → chaque test s'actualise en temps réel
- Bouton "Lancer" individuel par test
- Console de sortie à droite : logs en temps réel avec couleurs (vert=ok, rouge=erreur)
- Timestamp pour chaque résultat
- Résumé final : X/Y tests passés, durée totale

### Onglet 4 — Micro / TTS
- Section Microphone :
  - Bouton rond "Enregistrer" avec animation d'ondes pendant l'enregistrement
  - Durée configurable (slider 3-10 secondes)
  - Résultat de transcription affiché après
  - Message clair si mode Docker : "Mode Docker : micro non disponible.
    Lance python main.py en natif pour tester le micro."
- Section TTS :
  - Champ texte à synthétiser
  - Sélecteur de voix (ff_siwis, en_us, etc.)
  - Bouton "Générer" → player audio HTML5 avec le WAV généré
  - Durée de génération affichée

### Onglet 5 — Logs & Fichiers
- Deux colonnes :
  - Logs système : terminal-style, auto-refresh 5s, bouton effacer
  - Gestionnaire fichiers : liste avec taille/date, boutons créer/lire/supprimer

---

## MISE À JOUR docker-compose.yml

Ajouter le port 5000 au service jarvis :
```yaml
ports:
  - "5000:5000"
command: python server.py
```

---

## MISE À JOUR deploy/install_rpi.sh

Ajouter à la fin :
- Mettre à jour jarvis.service pour lancer server.py au lieu de main.py
- Afficher : "Dashboard disponible sur http://<IP_RPI>:5000"

---

## MISE À JOUR deploy/README_deploy.md

Ajouter section "Accès au dashboard" :
- Sur Mac (Docker) : http://localhost:5000
- Sur RPi (natif) : http://<IP_RPI>:5000
- Depuis n'importe quel appareil du réseau local : http://<IP_RPI>:5000

---

## CONTRAINTES

- Zéro dépendance frontend (pas de React, Vue, Bootstrap, jQuery)
- HTML/CSS/JS vanilla uniquement
- Le dashboard fonctionne même si le micro est indisponible (mode Docker)
- Toutes les actions destructives (vider mémoire, supprimer fichier) 
  demandent confirmation via window.confirm()
- Les appels API qui échouent affichent un message d'erreur inline 
  (pas d'alert())
- Le player audio TTS utilise l'élément HTML5 <audio> natif
- SSE pour les tests en temps réel (pas de polling)
- Auto-reconnexion SSE si la connexion est perdue

---

## ORDRE D'EXÉCUTION

1. Créer api/__init__.py et toutes les routes
2. Créer server.py
3. Créer dashboard/style.css
4. Créer dashboard/api.js
5. Créer dashboard/index.html
6. Mettre à jour docker-compose.yml et install_rpi.sh
7. Lancer : docker compose up
8. Vérifier que http://localhost:5000 répond
9. Tester chaque onglet et corriger les erreurs

Lance-toi maintenant dans l'ordre.
```

---