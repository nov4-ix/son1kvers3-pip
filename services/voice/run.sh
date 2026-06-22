#!/usr/bin/env bash
# SON1KVERS3 Voice Service — startup script
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "⬡ SON1KVERS3 — Voice Service"

# Crear entorno virtual si no existe
if [ ! -d ".venv" ]; then
    echo "→ Creando entorno virtual..."
    python3 -m venv .venv
fi

source .venv/bin/activate

echo "→ Instalando dependencias..."
pip install -q -r requirements.txt

echo "→ Iniciando servidor en puerto 8002..."
uvicorn voice_service:app --host 0.0.0.0 --port 8002 --workers 1
