// ─── SON1KVERSE — API Server ──────────────────────────────────────────────────

import Fastify from 'fastify'
import cors from '@fastify/cors'
import helmet from '@fastify/helmet'
import { config } from '../config/index.js'
import { errorHandlerPlugin } from './plugins/error-handler.js'
import { orchestrateRoutes } from './routes/orchestrate.js'
import { profileRoutes } from './routes/profile.js'
import { memoryRoutes } from './routes/memory.js'
import { voiceRoutes } from './routes/voice.js'

export async function buildServer() {
  const app = Fastify({
    logger: config.NODE_ENV === 'development'
      ? { level: config.LOG_LEVEL, transport: { target: 'pino-pretty', options: { colorize: true } } }
      : { level: config.LOG_LEVEL },
  })

  // ─── Plugins ────────────────────────────────────────────────────────────────
  await app.register(cors, {
    origin: config.NODE_ENV === 'development' ? true : ['https://son1kverse.com'],
  })
  await app.register(helmet)
  await app.register(errorHandlerPlugin)

  // ─── Health check ────────────────────────────────────────────────────────────
  app.get('/health', async () => ({
    status:  'ok',
    version: config.SYSTEM_VERSION,
    pixel:   'online',
    ts:      new Date().toISOString(),
  }))

  // ─── API Routes ──────────────────────────────────────────────────────────────
  await app.register(orchestrateRoutes, { prefix: '/api/v1' })
  await app.register(profileRoutes,     { prefix: '/api/v1' })
  await app.register(memoryRoutes,      { prefix: '/api/v1' })
  await app.register(voiceRoutes,       { prefix: '/api/v1' })

  return app
}
