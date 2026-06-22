FROM python:3.11-slim

WORKDIR /app

# Instalar dependencias del sistema (libsndfile para soundfile)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libsndfile1 \
    ffmpeg \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Instalar dependencias Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código fuente
COPY . .

# Crear directorios de salida
RUN mkdir -p outputs /tmp/son1kverse_music

EXPOSE 8001

HEALTHCHECK --interval=20s --timeout=10s --start-period=30s --retries=5 \
    CMD curl -f http://localhost:8001/health || exit 1

CMD ["uvicorn", "music_service:app", "--host", "0.0.0.0", "--port", "8001", "--workers", "1"]
