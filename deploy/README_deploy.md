# Guide de déploiement Jarvis sur Raspberry Pi 4

## 1. Prérequis

- Raspberry Pi 4 (recommandé : 4 Go RAM minimum)
- Raspberry Pi OS 64-bit (Bookworm ou Bullseye)
- Micro USB connecté
- Haut-parleur ou casque (jack 3.5mm ou HDMI)
- Connexion internet active
- Compte Groq (gratuit) → https://console.groq.com

---

## 2. Étape 1 : Copier le projet sur le RPi

**Option A — via SCP (depVuis le Mac) :**
```bash
scp -r ~/assistant-ia pi@<IP_DU_RPI>:~/
```

**Option B — via Git :**
```bash
# Sur le RPi :
git clone <ton_repo_git> ~/assistant-ia
```

**Trouver l'IP du RPi :**
```bash
# Sur le RPi :
hostname -I
```

---

## 3. Étape 2 : Configurer le fichier .env

```bash
cd ~/assistant-ia
cp .env.example .env
nano .env
```

Remplis les valeurs :
```
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxx      ← obligatoire
GMAIL_ADDRESS=ton@gmail.com            ← optionnel
GMAIL_PASSWORD=xxxx xxxx xxxx xxxx     ← mot de passe d'application Gmail
ASSISTANT_NAME=Jarvis
```

> Pour Gmail : crée un mot de passe d'application dans
> Compte Google → Sécurité → Authentification à 2 facteurs → Mots de passe des applications

---

## 4. Étape 3 : Lancer le script d'installation

```bash
bash ~/assistant-ia/deploy/install_rpi.sh
```

Le script va :
1. Vérifier l'architecture ARM64
2. Mettre à jour le système
3. Installer les dépendances apt
4. Créer l'environnement Python virtuel
5. Installer les dépendances Python
6. Lancer les tests automatiques
7. Proposer d'installer le service systemd

---

## 5. Étape 4 : Tester manuellement

```bash
cd ~/assistant-ia
source venv/bin/activate
python main.py
```

Tu devrais voir :
```
🎤 Mode natif détecté → Interface VOCALE complète
Jarvis est prêt. Dites 'au revoir' pour quitter.
```

---

## 6. Étape 5 : Activer le service systemd (démarrage automatique)

```bash
sudo systemctl enable jarvis
sudo systemctl start jarvis
sudo systemctl status jarvis
```

Pour désactiver :
```bash
sudo systemctl stop jarvis
sudo systemctl disable jarvis
```

---

## 7. Dépannage audio

**Lister les périphériques audio :**
```bash
aplay -l    # haut-parleurs
arecord -l  # micros
```

**Régler les volumes :**
```bash
alsamixer
```

**Tester le micro (5 secondes) :**
```bash
arecord -d 5 -f cd test.wav && aplay test.wav
```

**Tester le haut-parleur :**
```bash
speaker-test -t wav -c 2
```

**Problème : "no soundcard found" :**
```bash
sudo usermod -aG audio pi
# puis redémarrer
```

---

## 8. Commandes utiles

```bash
# Voir les logs en direct
journalctl -u jarvis -f

# Statut du service
sudo systemctl status jarvis

# Redémarrer le service
sudo systemctl restart jarvis

# Mettre à jour le code
cd ~/assistant-ia && git pull
sudo systemctl restart jarvis
```

---

## 9. Accès au dashboard

Le dashboard web Jarvis est accessible sur le port **5000** :

| Environnement | URL |
|---|---|
| Mac (Docker) | http://localhost:5000 |
| Raspberry Pi (natif) | http://\<IP_RPI\>:5000 |
| Depuis n'importe quel appareil du réseau local | http://\<IP_RPI\>:5000 |

**Trouver l'IP du RPi :**
```bash
hostname -I
```

**Lancer le dashboard :**
```bash
cd ~/assistant-ia
source venv/bin/activate
python server.py
```

Le dashboard permet de :
- Chatter avec Jarvis (onglet **Chat IA**)
- Lancer les tests automatisés en streaming temps réel (onglet **Tests**)
- Tester le micro (STT) et la synthèse vocale (TTS)
- Consulter les logs système et gérer les fichiers

---

## 10. Performances attendues sur RPi 4

| Composant | Temps typique |
|-----------|--------------|
| Chargement Whisper tiny | ~5s au démarrage |
| Transcription 5s audio | ~2-3s |
| Appel Groq API | ~0.5-1s |
| Synthèse Kokoro (phrase courte) | ~1-2s |

**Total latence réponse : environ 4-6 secondes** — acceptable pour un assistant vocal local.
