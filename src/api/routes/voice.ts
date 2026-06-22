// ─── SON1KVERSE — Voice Route ─────────────────────────────────────────────────
// Proxy hacia el Voice Service (Python/FastAPI en puerto 8002)

import type { FastifyInstance } from 'fastify'
import { z } from 'zod'
import { successResponse } from '../../core/contracts.js'
import { ValidationError } from '../../core/errors.js'

const VOICE_SERVICE_URL = process.env.VOICE_SERVICE_URL ?? 'http://localhost:8002'

const SynthesizeSchema = z.object({
  text:     z.string().min(1).max(5000),
  voice_id: z.string().optional(),
  provider: z.string().optional(),
  language: z.string().default('es'),
  settings: z.record(z.unknown()).default({}),
})

const CloneVoiceSchema = z.object({
  voice_name:  z.string().min(2).max(100),
  description: z.string().max(500).optional(),
  provider:    z.string().optional(),
})

export async function voiceRoutes(app: FastifyInstance): Promise<void> {

  // GET /api/v1/voice/health
  app.get('/voice/health', async (_req, reply) => {
    const res = await fetch(`${VOICE_SERVICE_URL}/health`)
    const data = await res.json()
    return reply.status(res.status).send(data)
  })

  // POST /api/v1/voice/synthesize
  app.post('/voice/synthesize', async (req, reply) => {
    const parsed = SynthesizeSchema.safeParse(req.body)
    if (!parsed.success) throw new ValidationError(parsed.error.flatten())

    const res = await fetch(`${VOICE_SERVICE_URL}/synthesize`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(parsed.data),
    })

    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: 'Voice service error' }))
      return reply.status(res.status).send({ error: err })
    }

    const data = await res.json()
    return reply.status(200).send(successResponse(data))
  })

  // GET /api/v1/voice/providers
  app.get('/voice/providers', async (_req, reply) => {
    const res = await fetch(`${VOICE_SERVICE_URL}/voices`)
    const data = await res.json()
    return reply.status(res.status).send(data)
  })
}
