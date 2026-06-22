// ─── SON1KVERSE — Config ──────────────────────────────────────────────────────
// Toda variable de entorno pasa por Zod antes de usarse.
// Si falta algo crítico, el proceso falla al arrancar con mensaje claro.

import { z } from 'zod'

const ConfigSchema = z.object({
  NODE_ENV:    z.enum(['development', 'production', 'test']).default('development'),
  PORT:        z.coerce.number().default(3000),
  HOST:        z.string().default('0.0.0.0'),

  DATABASE_URL: z.string().default('file:./son1kverse.db'),

  JWT_SECRET:     z.string().min(32, 'JWT_SECRET debe tener al menos 32 chars'),
  JWT_EXPIRES_IN: z.string().default('7d'),

  OPENAI_API_KEY:      z.string().optional(),
  OPENROUTER_API_KEY:  z.string().optional(),
  MUSIC_SERVICE_URL: z.string().url().default('http://localhost:8001'),
  OLLAMA_BASE_URL: z.string().url().default('http://localhost:11434'),
  MUSICGEN_API_URL:    z.string().url().optional(),

  PIXEL_DEFAULT_MODEL:  z.string().default('anthropic/claude-3-haiku'),
  PIXEL_ANALYSIS_MODEL: z.string().default('anthropic/claude-3-haiku'),

  EMBEDDING_MODEL:    z.string().default('text-embedding-ada-002'),
  USE_MOCK_PROVIDER: z.coerce.boolean().default(false),
  MAX_MEMORY_CONTEXT: z.coerce.number().int().min(1).max(50).default(10),

  LOG_LEVEL:       z.enum(['trace', 'debug', 'info', 'warn', 'error']).default('info'),
  SYSTEM_VERSION:  z.string().default('0.1.0'),
})

function loadConfig() {
  const result = ConfigSchema.safeParse(process.env)
  if (!result.success) {
    console.error('\n❌  SON1KVERSE — Configuración inválida:\n')
    for (const [field, issues] of Object.entries(result.error.flatten().fieldErrors)) {
      console.error(`  ${field}: ${(issues as string[]).join(', ')}`)
    }
    console.error('\nCopia .env.example a .env y completa los valores requeridos.\n')
    process.exit(1)
  }
  return result.data
}

export const config = loadConfig()
export type Config = z.infer<typeof ConfigSchema>
