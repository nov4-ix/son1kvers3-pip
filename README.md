# ⬡ SON1KVERS3

> **Sistema Operativo Creativo para Artistas**  
> Preserva, desarrolla y expresa la identidad artística mediante inteligencia artificial.

---

## Arquitectura

```
son1kverse/
├── src/                        # Orquestador principal (TypeScript/Fastify)
│   ├── core/                   # Contratos, tipos, errores, eventos
│   ├── orchestration/          # Pixel (orquestador de agentes)
│   ├── agents/                 # MusicAgent, LyricsAgent, StrategyAgent, VisualAgent
│   ├── identity/               # IdentityService — perfil artístico del usuario
│   ├── memory/                 # MemoryService — embeddings y contexto
│   ├── analysis/               # AnalysisService — clasificación de intent
│   ├── providers/              # OllamaProvider, OpenRouterProvider
│   └── api/                    # Server Fastify + rutas REST
│
├── services/
│   ├── music/                  # Music Service (Python/FastAPI — puerto 8001)
│   │   ├── providers/          # AceStepProvider, MusicGenProvider, StableAudio, Riffusion
│   │   ├── pipeline/           # analysis.py, mastering.py, normalization.py, stitching.py
│   │   └── storage/            # OutputStorage
│   │
│   └── voice/                  # Voice Service (Python/FastAPI — puerto 8002)
│       ├── providers/          # ElevenLabsProvider, BarkProvider
│       └── services/           # VoiceProviderRegistry
│
├── tests/
│   ├── unit/                   # Tests unitarios (pytest + Node test runner)
│   └── integration/            # Tests de integración (requieren servicios activos)
│
├── prisma/                     # Schema de base de datos (SQLite dev / PostgreSQL prod)
├── docker-compose.yml          # Stack completo: orchestrator + music + voice + postgres + redis
├── Makefile                    # Comandos de desarrollo simplificados
└── .env.example                # Plantilla de variables de entorno
```

## Stack tecnológico

| Capa | Tecnología |
|------|-----------|
| Orquestador | Node.js 22 + TypeScript + Fastify |
| Music Service | Python 3.11 + FastAPI + soundfile + numpy |
| Voice Service | Python 3.11 + FastAPI + ElevenLabs/Bark |
| Base de datos | SQLite (dev) / PostgreSQL 16 (prod) |
| Cache/Eventos | Redis 7 |
| Contenedores | Docker + Docker Compose |
| LLM | Ollama (local) / OpenRouter (cloud) |

## Inicio rápido

### 1. Configurar variables de entorno
```bash
cp .env.example .env
# Edita .env con tus API keys
```

### 2. Instalar dependencias
```bash
make install
```

### 3. Iniciar servicios individualmente (desarrollo)
```bash
# Terminal 1: Music Service
make music

# Terminal 2: Voice Service
make voice

# Terminal 3: Orquestador
make dev
```

### 4. O levantar todo con Docker
```bash
make docker-up
```

## Endpoints principales

### Orquestador (`http://localhost:3000`)
| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/health` | Estado del sistema |
| POST | `/api/v1/orchestrate` | Flujo principal de Pixel |
| POST | `/api/v1/feedback` | Feedback del artista |
| GET | `/api/v1/profile/:id` | Perfil artístico |
| POST | `/api/v1/voice/synthesize` | Síntesis de voz (proxy) |

### Music Service (`http://localhost:8001`)
| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/health` | Estado del servicio |
| POST | `/generate` | Generar audio musical |
| GET | `/audio/{filename}` | Servir archivo de audio |

### Voice Service (`http://localhost:8002`)
| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/health` | Estado del servicio |
| POST | `/synthesize` | Síntesis TTS |
| POST | `/voices/clone` | Clonar voz desde muestra |
| GET | `/voices` | Listar proveedores disponibles |

## Tests
```bash
make test-unit        # Tests unitarios
make test-integration # Tests de integración (servicios activos requeridos)
make test             # Todos los tests
```

## Proveedores de música disponibles

| Proveedor | Tipo | Requiere |
|-----------|------|---------|
| `ace_step` | Generación (fal.ai) | `FAL_KEY` |
| `musicgen` | Generación local | Transformers |
| `stable_audio` | Generación (fal.ai) | `FAL_KEY` |
| `riffusion` | Generación (fal.ai) | `FAL_KEY` |

## Proveedores de voz disponibles

| Proveedor | Tipo | Requiere |
|-----------|------|---------|
| `elevenlabs` | TTS + Clonado | `ELEVENLABS_API_KEY` |
| `bark` | TTS local | `pip install bark` |

## Principios de diseño

- **Desacoplamiento total**: el orquestador no conoce implementaciones, sólo contratos.
- **Independencia tecnológica**: cualquier proveedor puede reemplazarse sin cambiar la lógica de negocio.
- **Fallback en cascada**: si el proveedor preferido falla, el sistema prueba el siguiente disponible.
- **La arquitectura perdura**: válida incluso si los modelos actuales dejan de existir.

---

*SON1KVERS3 — La música es sólo una de las formas de materializar una idea.*
