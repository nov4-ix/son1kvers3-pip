// ─── SON1KVERSE — Orchestrate Route ──────────────────────────────────────────

import type { FastifyInstance } from 'fastify'
import type { OrchestrationRequest } from '../../core/types.js'
import { OrchestrationRequestSchema, FeedbackSchema, successResponse } from '../../core/contracts.js'
import { ValidationError } from '../../core/errors.js'
import { Pixel } from '../../orchestration/Pixel.js'

const pixel = new Pixel()

export async function orchestrateRoutes(app: FastifyInstance): Promise<void> {
  // POST /api/v1/orchestrate — el flujo principal de Pixel
  app.post('/orchestrate', async (req, reply) => {
    const parsed = OrchestrationRequestSchema.safeParse(req.body)
    if (!parsed.success) throw new ValidationError(parsed.error.flatten())

    const data = parsed.data
    const request: OrchestrationRequest = {
      prompt:    data.prompt,
      profileId: data.profileId,
      sessionId: data.sessionId,
      ...(data.options ? {
        options: {
          ...(data.options.forceAgent    ? { forceAgent:    data.options.forceAgent }    : {}),
          ...(data.options.forceProvider ? { forceProvider: data.options.forceProvider } : {}),
          ...(data.options.forceModel    ? { forceModel:    data.options.forceModel }    : {}),
        }
      } : {}),
    }
    const result = await pixel.orchestrate(request)
    return reply.status(200).send(successResponse(result))
  })

  // POST /api/v1/feedback — feedback del artista sobre un resultado
  app.post('/feedback', async (req, reply) => {
    const parsed = FeedbackSchema.safeParse(req.body)
    if (!parsed.success) throw new ValidationError(parsed.error.flatten())

    await pixel.processFeedback(parsed.data)
    return reply.status(200).send(successResponse({ ok: true }))
  })
}
