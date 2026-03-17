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
RUN mkdir -p /app/data /app/data/documents /app/logs

# Point d'entrée
CMD ["python", "main.py"]
