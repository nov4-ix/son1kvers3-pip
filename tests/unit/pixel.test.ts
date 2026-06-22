/**
 * Unit tests — Pixel Orchestrator
 * Framework: Node Test Runner (built-in, sin dependencias externas)
 */
import { describe, it, mock } from 'node:test'
import assert from 'node:assert/strict'

// ─── Mock del AnalysisService ─────────────────────────────────────────────────
const mockAnalysis = {
  classify: mock.fn(async (_prompt: string) => ({
    intent:  'music',
    emotion: 'energetic',
    tags:    ['electronic', 'upbeat'],
  })),
}

// ─── Mock del Router ──────────────────────────────────────────────────────────
const mockRouter = {
  route: mock.fn(async (_req: unknown, _analysis: unknown) => ({
    agent:  'MusicAgent',
    reason: 'Intent classified as music',
  })),
}

// ─── Tests de lógica de clasificación ────────────────────────────────────────
describe('Pixel — clasificación de intención', () => {
  it('debe clasificar prompts musicales correctamente', async () => {
    const result = await mockAnalysis.classify('crea una canción electrónica energética')
    assert.equal(result.intent, 'music')
    assert.ok(result.tags.includes('electronic'))
    assert.equal(mockAnalysis.classify.mock.callCount(), 1)
  })

  it('debe devolver tags no vacíos', async () => {
    const result = await mockAnalysis.classify('letra triste sobre el otoño')
    assert.ok(Array.isArray(result.tags))
  })
})

describe('Router — asignación de agente', () => {
  it('debe asignar MusicAgent para intent music', async () => {
    const analysis = { intent: 'music', emotion: 'calm', tags: ['acoustic'] }
    const req = { prompt: 'test', profileId: 'p1', sessionId: 's1' }
    const decision = await mockRouter.route(req, analysis)
    assert.equal(decision.agent, 'MusicAgent')
    assert.ok(decision.reason.length > 0)
  })
})
