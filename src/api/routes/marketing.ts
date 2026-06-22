// ─── SON1KVERSE — Marketing Route ────────────────────────────────────────────
// Endpoints REST para generación de contenido y marketing automático.

import type { FastifyInstance } from 'fastify'
import { z } from 'zod'
import { successResponse } from '../../core/contracts.js'
import { ValidationError } from '../../core/errors.js'

const ANALYTICS_SERVICE_URL = process.env.ANALYTICS_SERVICE_URL ?? 'http://localhost:8003'

const CreatorProfileSchema = z.object({
  content_type:    z.string(),
  target_audience: z.string(),
  platforms:       z.array(z.string()).min(1),
  content_goals:   z.string(),
  additional_info: z.string().optional(),
})

const TrackGenerationSchema = z.object({
  session_id:      z.string(),
  user_id:         z.string(),
  prompt:          z.string(),
  style:           z.string().default(''),
  duration:        z.number().default(0),
  tempo:           z.number().int().default(120),
  scale:           z.string().default(''),
  instruments:     z.array(z.string()).default([]),
  mood:            z.string().default(''),
  ai_enhanced:     z.boolean().default(true),
  generation_time: z.number().default(0),
  success:         z.boolean().default(true),
  error_message:   z.string().optional(),
})

export async function marketingRoutes(app: FastifyInstance): Promise<void> {

  // ─── Analytics proxy ─────────────────────────────────────────────────────

  app.get('/analytics/health', async (_req, reply) => {
    const res = await fetch(`${ANALYTICS_SERVICE_URL}/health`)
    return reply.status(res.status).send(await res.json())
  })

  app.get('/analytics', async (req, reply) => {
    const { days = '7' } = req.query as { days?: string }
    const res = await fetch(`${ANALYTICS_SERVICE_URL}/analytics?days=${days}`)
    return reply.status(res.status).send(await res.json())
  })

  app.post('/analytics/track/generation', async (req, reply) => {
    const parsed = TrackGenerationSchema.safeParse(req.body)
    if (!parsed.success) throw new ValidationError(parsed.error.flatten())
    const res = await fetch(`${ANALYTICS_SERVICE_URL}/track/generation`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(parsed.data),
    })
    return reply.status(res.status).send(await res.json())
  })
}
