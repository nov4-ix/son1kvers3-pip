#!/usr/bin/env bash
# ─── SON1KVERS3 Music Service — Startup Script ──────────────────────────────
set -e

# Configuración del puerto
PORT=${PORT:-8001}
HOST=${HOST:-0.0.0.0}

echo "⬡ Iniciando SON1KVERS3 Music Service..."
echo "  Escuchando en http://$HOST:$PORT"

# Obtener directorio del script
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR"

# Verificar entorno virtual
if [ -d ".venv" ]; then
    echo "✓ Entorno virtual .venv detectado. Activando..."
    # shellcheck disable=SC1091
    source .venv/bin/activate
elif [ -d "venv" ]; then
    echo "✓ Entorno virtual venv detectado. Activando..."
    # shellcheck disable=SC1091
    source venv/bin/activate
else
    echo "⚠ Entorno virtual no detectado. Creando uno nuevo..."
    python3 -m venv .venv
    # shellcheck disable=SC1091
    source .venv/bin/activate
    echo "→ Instalando dependencias de requirements.txt..."
    pip install --upgrade pip
    pip install -r requirements.txt
fi

# Arrancar uvicorn
exec uvicorn music_service:app --host "$HOST" --port "$PORT" --log-level info
