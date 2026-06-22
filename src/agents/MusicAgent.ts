// ─── SON1KVERSE — MusicAgent v2 ──────────────────────────────────────────────
//
// El MusicAgent ahora tiene tres responsabilidades:
//
// 1. Enriquecer el prompt con identidad del usuario (PromptEnricher)
// 2. Mandar el prompt enriquecido al microservicio Python (ACEStepGenerator)
// 3. Guardar la firma de identidad en memoria para que Pixel aprenda
//
// El ciclo completo:
//   Intent → PromptEnricher → ACEStep API → son1k-heart pipeline → Audio
//        ↑                                                              ↓
//        └──────────────── IdentitySignature → MemoryService ──────────┘
// ─────────────────────────────────────────────────────────────────────────────

import type { IAgent } from '../core/interfaces.js'
import type {
  ArtistProfile,
  CreativeIntent,
  CreativeResult,
  MemoryEntry,
} from '../core/types.js'
import { AgentType, ArtifactType, MemoryType, ProviderType } from '../core/types.js'
import { PromptEnricher } from '../orchestration/PromptEnricher.js'
import { eventBus, SystemEvent } from '../core/events.js'
import { config } from '../config/index.js'

// ─── Tipos ────────────────────────────────────────────────────────────────────

interface AgentContext {
  intent:    CreativeIntent
  profile:   ArtistProfile
  memories:  MemoryEntry[]
  sessionId: string
}

interface MusicServiceResponse {
  success:    boolean
  audio_url?: string
  duration?:  number
  metadata?:  Record<string, unknown>
  error?:     string
}

// ─── MusicAgent ──────────────────────────────────────────────────────────────

export class MusicAgent implements IAgent {
  readonly type = AgentType.MUSIC
  readonly supportedTypes = [AgentType.MUSIC]

  private readonly enricher: PromptEnricher

  canHandle(intent: CreativeIntent): boolean {
    return intent.type === AgentType.MUSIC
  }

  buildSystemPrompt(_profile: ArtistProfile): string {
    return ''  // MusicAgent orquesta vía microservicio Python
  }

  constructor() {
    this.enricher = new PromptEnricher()
  }

  async execute(ctx: AgentContext): Promise<CreativeResult> {
    const { intent, profile, memories, sessionId } = ctx
    const startTime = Date.now()

    eventBus.emit(SystemEvent.AGENT_SELECTED, {
      sessionId,
      agentType: this.type,
      intent,
    })

    // ─── 1. Enriquecer el prompt con identidad del usuario ─────────────────
    const enriched = this.enricher.enrich(
      intent.rawPrompt,
      profile,
      intent,
      memories,
    )

    console.log(`⬡  MusicAgent — prompt enriquecido con ${enriched.enrichmentSources.length} fuentes`)
    console.log(`   BPM: ${enriched.targetBpm} | Key: ${enriched.targetKey} | Secciones: ${enriched.sectionStructure.length}`)

    if (config.NODE_ENV === 'development') {
      console.log(`   Prompt ACE-Step: ${enriched.aceStepPrompt.slice(0, 120)}...`)
    }

    // ─── 2. Llamar al microservicio Python de generación ──────────────────
    const musicResponse = await this.callMusicService(enriched, sessionId)

    // ─── 3. Construir el resultado ─────────────────────────────────────────
    const result: CreativeResult = {
      id:          crypto.randomUUID(),
      type:        ArtifactType.MUSIC_PROMPT,
      content: {
        // Prompt listo para ACE-Step (útil para regenerar o ajustar)
        aceStepPrompt:   enriched.aceStepPrompt,

        // Parámetros musicales resueltos
        bpm:             enriched.targetBpm,
        key:             enriched.targetKey,
        duration:        enriched.targetDuration,
        sectionStructure: enriched.sectionStructure,

        // URL del audio generado (si el servicio respondió)
        ...(musicResponse.audio_url && { audioUrl: musicResponse.audio_url }),
        ...(musicResponse.duration && { audioDuration: musicResponse.duration }),

        // Qué aportó cada fuente (transparencia para el usuario)
        enrichmentSources: enriched.enrichmentSources,

        // Metadata del pipeline
        ...(musicResponse.metadata && { pipelineMetadata: musicResponse.metadata }),

        // Descripción legible del resultado
        description: this.buildDescription(enriched, profile),
      },
      agentUsed:    AgentType.MUSIC,
      modelUsed:    'ace-step-1.5',
      providerUsed: ProviderType.OPENROUTER,
      prompt:    intent.rawPrompt,
      intent,
      createdAt: new Date(),
      metadata: { durationMs: Date.now() - startTime },
    }

    // ─── 4. Guardar firma de identidad en memoria ──────────────────────────
    // Este es el ciclo de aprendizaje: cada generación actualiza el perfil
    await this.saveIdentitySignature(enriched, profile.id, sessionId)

    return result
  }

  // ─── Llamada al microservicio Python ──────────────────────────────────────

  private async callMusicService(
    enriched:  ReturnType<PromptEnricher['enrich']>,
    sessionId: string,
  ): Promise<MusicServiceResponse> {

    const musicServiceUrl = config.MUSIC_SERVICE_URL ?? 'http://localhost:8001'

    try {
      const response = await fetch(`${musicServiceUrl}/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          // El EnrichedMusicPrompt serializado — Python lo consume directo
          aceStepPrompt:   enriched.aceStepPrompt,
          targetBpm:       enriched.targetBpm,
          targetKey:       enriched.targetKey,
          targetDuration:  enriched.targetDuration,
          sectionStructure: enriched.sectionStructure,
          sessionId,
        }),
        signal: AbortSignal.timeout(180_000), // 3 minutos máximo
      })

      if (!response.ok) {
        const err = await response.text()
        console.error(`Music service error ${response.status}: ${err}`)
        return { success: false, error: err }
      }

      return await response.json() as MusicServiceResponse

    } catch (err) {
      // Si el servicio no está disponible, devolver el prompt enriquecido
      // El usuario puede usarlo manualmente en ACE-Step o en son1kvers3.com
      console.warn(`Music service no disponible: ${err instanceof Error ? err.message : String(err)}`)
      console.warn('Devolviendo prompt enriquecido sin audio generado')

      return {
        success: false,
        error:   'Music service unavailable — prompt enriquecido disponible',
      }
    }
  }

  // ─── Persistencia de identidad ────────────────────────────────────────────

  private async saveIdentitySignature(
    enriched:  ReturnType<PromptEnricher['enrich']>,
    profileId: string,
    sessionId: string,
  ): Promise<void> {
    // Emitir evento para que PixelObserver lo capture y persista
    eventBus.emit(SystemEvent.IDENTITY_EVOLVED, {
      profileId,
      sessionId,
      signature: enriched.identitySignature,
      enrichmentSources: enriched.enrichmentSources,
      timestamp: new Date(),
    })
  }

  // ─── Descripción legible ──────────────────────────────────────────────────

  private buildDescription(
    enriched: ReturnType<PromptEnricher['enrich']>,
    profile:  ArtistProfile,
  ): string {
    const sections = enriched.sectionStructure.map(s => s.type).join(' → ')
    return (
      `Track de ${Math.round(enriched.targetDuration / 60)}:${String(enriched.targetDuration % 60).padStart(2, '0')} min. ` +
      `${enriched.targetBpm} BPM, ${enriched.targetKey}. ` +
      `Estructura: ${sections}. ` +
      `Basado en ${enriched.enrichmentSources.length} fuentes de identidad de ${profile.alias}.`
    )
  }
}
