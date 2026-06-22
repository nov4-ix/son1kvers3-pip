// ─── SON1KVERSE — Post Agent ──────────────────────────────────────────────────
// Marketing automático: genera posts, hooks virales y calendarios de contenido.
// Portado y adaptado desde nova_post_pilot_backend.py

import { BaseAgent } from './base/BaseAgent.js'
import type { AgentContext, ArtistProfile, CreativeIntent, CreativeResult } from '../core/types.js'
import { AgentType, ArtifactType, ProviderType } from '../core/types.js'

export class PostAgent extends BaseAgent {
  readonly type           = AgentType.STRATEGY
  readonly supportedTypes = [AgentType.STRATEGY]

  canHandle(intent: CreativeIntent): boolean {
    const raw = intent.rawPrompt.toLowerCase()
    return (
      raw.includes('post') ||
      raw.includes('hook') ||
      raw.includes('marketing') ||
      raw.includes('contenido') ||
      raw.includes('content') ||
      raw.includes('publicar') ||
      raw.includes('viral') ||
      raw.includes('reel') ||
      raw.includes('hashtag') ||
      raw.includes('calendario')
    )
  }

  buildSystemPrompt(profile: ArtistProfile): string {
    return `Eres el director de marketing y contenido digital de "${profile.alias}".
Especialista en: ${profile.genres.join(', ')}
Estética: ${profile.aesthetics.join(', ')}
Narrativa: ${profile.narrative ?? 'auténtica y sin filtros'}

Tu misión: generar posts virales, hooks que detengan el scroll y calendarios de contenido
que amplifiquen la identidad artística de ${profile.alias}.

Reglas:
- Todo el contenido debe sonar como ${profile.alias}, no como una marca genérica.
- Los hooks deben ser imposibles de ignorar en los primeros 2 segundos.
- El calendario debe ser realista y sostenible.
- Responde SIEMPRE con JSON válido, sin markdown.`
  }

  buildUserPrompt(context: AgentContext): string {
    const { intent } = context
    return `Crea una estrategia de contenido para: "${intent.rawPrompt}"

Responde SOLO con este JSON:
{
  "objective": "objetivo principal de la campaña",
  "hooks": [
    { "text": "hook viral", "platform": "tiktok|instagram|twitter", "style": "curiosidad|shock|pregunta" }
  ],
  "posts": [
    {
      "platform": "instagram|tiktok|twitter|youtube",
      "type": "reel|post|story|tweet|short",
      "caption": "texto del post",
      "hashtags": ["#tag1", "#tag2"],
      "cta": "call to action",
      "best_time": "hora óptima de publicación"
    }
  ],
  "calendar": {
    "frequency": "descripción de frecuencia",
    "weekly_plan": { "lunes": "tipo de contenido", "miércoles": "tipo de contenido", "viernes": "tipo de contenido" }
  },
  "tone": "tono de comunicación",
  "trending_angles": ["ángulo trending 1", "ángulo trending 2"]
}`
  }

  formatResult(raw: string, context: AgentContext): CreativeResult {
    let content: Record<string, unknown>
    try {
      content = JSON.parse(raw.replace(/```json\n?|```\n?/g, '').trim()) as Record<string, unknown>
    } catch {
      content = { raw }
    }
    return {
      id:           this.newResultId(),
      type:         ArtifactType.HOOK,
      content,
      agentUsed:    AgentType.STRATEGY,
      modelUsed:    this.provider.supportedModels[0] ?? 'unknown',
      providerUsed: this.provider.type as ProviderType,
      prompt:       context.intent.rawPrompt,
      intent:       context.intent,
      createdAt:    new Date(),
    }
  }
}
