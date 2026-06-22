FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libsndfile1 \
    ffmpeg \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p outputs /tmp/son1kverse_voice

EXPOSE 8002

HEALTHCHECK --interval=20s --timeout=10s --start-period=20s --retries=5 \
    CMD curl -f http://localhost:8002/health || exit 1

CMD ["uvicorn", "voice_service:app", "--host", "0.0.0.0", "--port", "8002", "--workers", "1"]
