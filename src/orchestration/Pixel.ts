// ─── SON1KVERSE — PIXEL ───────────────────────────────────────────────────────
//
// Pixel es el sistema operativo creativo.
// No genera contenido — dirige, orquesta y aprende.
//
// Flujo:
// 1. Analizar solicitud → CreativeIntent
// 2. Consultar memoria creativa
// 3. Consultar perfil artístico
// 4. Elegir agente + modelo via Router
// 5. Ejecutar agente con contexto completo
// 6. Guardar resultado en memoria
// 7. Aprender del feedback
// ─────────────────────────────────────────────────────────────────────────────

import type { IOrchestrator } from '../core/interfaces.js'
import type { CreativeResult, OrchestrationRequest } from '../core/types.js'
import type { FeedbackDTO } from '../core/contracts.js'
import { MemoryType } from '../core/types.js'
import { eventBus, SystemEvent } from '../core/events.js'
import { AnalysisService } from '../analysis/AnalysisService.js'
import { IdentityService } from '../identity/IdentityService.js'
import { MemoryService } from '../memory/MemoryService.js'
import { ArtifactRepository } from '../storage/repositories/ArtifactRepository.js'
import { Router } from './Router.js'
import { OpenRouterProvider } from '../providers/OpenRouterProvider.js'
import { OllamaProvider } from '../providers/OllamaProvider.js'
import { LyricsAgent } from '../agents/LyricsAgent.js'
import { MusicAgent } from '../agents/MusicAgent.js'
import { VisualAgent } from '../agents/VisualAgent.js'
import { StrategyAgent } from '../agents/StrategyAgent.js'
import { ProviderType } from '../core/types.js'
import { config } from '../config/index.js'

export class Pixel implements IOrchestrator {
  private readonly router:    Router
  private readonly analysis:  AnalysisService
  private readonly identity:  IdentityService
  private readonly memory:    MemoryService
  private readonly artifacts: ArtifactRepository

  constructor() {
    // Inicializar providers
    const openrouter = new OpenRouterProvider()
    const ollama     = new OllamaProvider()

    // Inicializar router
    this.router = new Router()
    this.router.registerProvider(ProviderType.OPENROUTER, openrouter)
    this.router.registerProvider(ProviderType.OLLAMA, ollama)

    // Registrar agentes
    this.router.registerAgent(new LyricsAgent(openrouter))
    this.router.registerAgent(new MusicAgent())
    this.router.registerAgent(new VisualAgent(openrouter))
    this.router.registerAgent(new StrategyAgent(openrouter))

    // Cargar reglas de routing por defecto
    this.router.loadDefaultRules()

    // Inicializar servicios
    this.analysis  = new AnalysisService(openrouter)
    this.identity  = new IdentityService()
    this.memory    = new MemoryService()
    this.artifacts = new ArtifactRepository()

    console.log('⬡  PIXEL inicializado — Sistema Operativo Creativo listo')
  }

  async orchestrate(request: OrchestrationRequest): Promise<CreativeResult> {
    const start = Date.now()
    const { prompt, profileId, sessionId, options } = request

    eventBus.emit(SystemEvent.ORCHESTRATION_STARTED, {
      sessionId, profileId, prompt, timestamp: new Date(),
    })

    try {
      // ─── 1. Cargar perfil artístico ───────────────────────────────────────
      const profile = await this.identity.getProfile(profileId)

      // ─── 2. Buscar contexto de memoria ───────────────────────────────────
      const memories = await this.memory.searchContext(
        prompt,
        profileId,
        config.MAX_MEMORY_CONTEXT,
      )

      // ─── 3. Analizar intención creativa ───────────────────────────────────
      const intent = await this.analysis.analyze(prompt, profile)

      // Aplicar overrides si el usuario los especificó
      if (options?.forceAgent)  intent.type = options.forceAgent
      if (options?.forceModel)  {} // el router lo tomará si se especifica

      // ─── 4. Seleccionar agente + provider vía Router ─────────────────────
      const { agent, provider, model } = this.router.route(intent)

      // Override de provider si se especificó
      const finalProvider = options?.forceProvider
        ? (this.router as unknown as { providers: Map<ProviderType, import('../core/interfaces.js').IProvider> })
            ['providers']?.get(options.forceProvider) ?? provider
        : provider

      eventBus.emit(SystemEvent.AGENT_SELECTED, {
        sessionId,
        agentType:    agent.type,
        providerType: finalProvider.type,
        model,
        intent,
      })

      // ─── 5. Ejecutar agente con contexto completo ─────────────────────────
      const result = await agent.execute({
        intent,
        profile,
        memories,
        sessionId,
      })

      // ─── 6. Persistir resultado como artifact ─────────────────────────────
      await this.artifacts.create(result, profileId, sessionId)

      // ─── 7. Guardar en memoria para futuras sesiones ──────────────────────
      const contentStr = typeof result.content === 'string'
        ? result.content
        : JSON.stringify(result.content)

      await this.memory.saveMemory({
        profileId,
        type:      MemoryType.LYRICS, // se ajusta por tipo de agente
        content:   `[${result.type}] ${prompt} → ${contentStr.slice(0, 300)}`,
        sessionId,
        tags:      intent.genre ?? [],
        context:   { agentUsed: result.agentUsed, model },
      })

      const durationMs = Date.now() - start
      eventBus.emit(SystemEvent.ORCHESTRATION_COMPLETED, {
        sessionId, result, durationMs, timestamp: new Date(),
      })

      console.log(`⬡  Pixel completó en ${durationMs}ms — agente: ${agent.type}, modelo: ${model}`)
      return result

    } catch (err) {
      eventBus.emit(SystemEvent.ORCHESTRATION_FAILED, {
        sessionId,
        error:     err instanceof Error ? err.message : String(err),
        prompt,
        timestamp: new Date(),
      })
      throw err
    }
  }

  async processFeedback(feedback: FeedbackDTO): Promise<void> {
    const { artifactId, score } = feedback
    const note = feedback.note
    const tags = feedback.tags

    // Actualizar feedback del artifact
    await this.artifacts.saveFeedback(artifactId, score, note)

    // Recuperar artifact para saber a qué perfil pertenece
    const artifact = await this.artifacts.findById(artifactId)

    // Evolucionar el perfil artístico según el feedback
    await this.identity.evolveFromFeedback(
      artifact.intent.profileContext?.id as string ?? '',
      { artifactId, score, ...(note ? { note } : {}), ...(tags ? { tags } : {}) },
    )

    eventBus.emit(SystemEvent.FEEDBACK_RECEIVED, {
      artifactId, score, note, timestamp: new Date(),
    })

    console.log(`⬡  Pixel procesó feedback: ${artifactId} → score ${score}`)
  }
}
