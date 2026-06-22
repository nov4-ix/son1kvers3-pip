// ─── SON1KVERSE — PromptEnricher ─────────────────────────────────────────────
//
// Esta es la capa de ventaja estratégica real de Son1kVerse.
//
// No manda lo que el usuario escribió a ACE-Step.
// Manda lo que Pixel sabe sobre el usuario, más lo que el usuario escribió.
//
// Después de 6 meses de uso, el prompt de nov4-ix no es:
//   "genera synthwave melancólico"
//
// Es:
//   "genera synthwave melancólico con BPM preferido de 108, tonalidad de Dm,
//    estética neon-retrofuturista, narrativa de resistencia digital, referencia
//    sonora Perturbator, emociones dominantes melancholy+rebellion, con los
//    vicios de producción específicos que el usuario ha validado en 47 tracks
//    anteriores: bajos muy presentes, reverb en hi-hats, pad de cuerdas en coro"
//
// Eso no se puede copiar con un fork de ACE-Step.
// ─────────────────────────────────────────────────────────────────────────────

import type { ArtistProfile, MemoryEntry, CreativeIntent } from '../core/types.js'

// ─── Tipos ───────────────────────────────────────────────────────────────────

export interface EnrichedMusicPrompt {
  // El prompt completo listo para mandar a ACE-Step
  aceStepPrompt:    string

  // Metadatos para el pipeline de son1k-heart
  targetBpm:        number
  targetKey:        string
  targetDuration:   number
  sectionStructure: SectionConfig[]

  // Contexto de identidad para guardar en memoria
  identitySignature: IdentitySignature

  // Debug: qué aportó cada fuente al prompt final
  enrichmentSources: EnrichmentSource[]
}

export interface SectionConfig {
  type:     'intro' | 'verse' | 'pre_chorus' | 'chorus' | 'bridge' | 'outro'
  duration: number   // segundos
  energy:   number   // 0.0 – 1.0
  prompt:   string   // prompt específico para esta sección
}

export interface IdentitySignature {
  // Lo que define al artista en esta sesión
  // Se guarda en memoria para que Pixel aprenda
  dominantEmotions: string[]
  productionHabits: string[]   // patrones que el usuario valida consistentemente
  avoidedPatterns:  string[]   // lo que el usuario siempre rechaza
  bpmTendency:      number
  keyTendency:      string
  narrativeTheme:   string
}

export interface EnrichmentSource {
  source:      'profile' | 'memory' | 'intent' | 'feedback_patterns' | 'user_input'
  contribution: string
  weight:      number   // 0.0 – 1.0, cuánto influyó en el prompt final
}

// ─── PromptEnricher ──────────────────────────────────────────────────────────

export class PromptEnricher {

  // ─── Punto de entrada principal ───────────────────────────────────────────

  enrich(
    userPrompt: string,
    profile:    ArtistProfile,
    intent:     CreativeIntent,
    memories:   MemoryEntry[],
  ): EnrichedMusicPrompt {

    const sources: EnrichmentSource[] = []

    // 1. Extraer patrones de la memoria histórica
    const feedbackPatterns = this.extractFeedbackPatterns(memories)
    if (feedbackPatterns.validated.length > 0) {
      sources.push({
        source:       'feedback_patterns',
        contribution: `Patrones validados: ${feedbackPatterns.validated.join(', ')}`,
        weight:       0.35,
      })
    }

    // 2. Leer el perfil artístico
    sources.push({
      source:       'profile',
      contribution: `Géneros: ${profile.genres.join(', ')} | BPM: ${profile.bpmRange.preferred} | Estética: ${profile.aesthetics.join(', ')}`,
      weight:       0.30,
    })

    // 3. Leer la intención analizada
    sources.push({
      source:       'intent',
      contribution: `Tipo: ${intent.type} | Emociones: ${intent.emotion.join(', ')} | Urgencia: ${intent.urgency}`,
      weight:       0.20,
    })

    // 4. El prompt original del usuario
    sources.push({
      source:       'user_input',
      contribution: userPrompt,
      weight:       0.15,
    })

    // Construir el prompt enriquecido
    const aceStepPrompt = this.buildAceStepPrompt(
      userPrompt,
      profile,
      intent,
      feedbackPatterns,
    )

    // Determinar parámetros musicales
    const targetBpm = this.resolveBpm(intent, profile, feedbackPatterns)
    const targetKey = this.resolveKey(intent, profile, feedbackPatterns)
    const targetDuration = this.resolveDuration(intent)

    // Construir estructura de secciones con prompts individuales
    const sectionStructure = this.buildSectionStructure(
      userPrompt,
      profile,
      intent,
      targetDuration,
      feedbackPatterns,
    )

    // Firma de identidad para memoria
    const identitySignature = this.buildIdentitySignature(
      profile,
      intent,
      feedbackPatterns,
    )

    return {
      aceStepPrompt,
      targetBpm,
      targetKey,
      targetDuration,
      sectionStructure,
      identitySignature,
      enrichmentSources: sources,
    }
  }

  // ─── Construcción del prompt para ACE-Step ────────────────────────────────

  private buildAceStepPrompt(
    userPrompt:      string,
    profile:         ArtistProfile,
    intent:          CreativeIntent,
    patterns:        FeedbackPatterns,
  ): string {

    const parts: string[] = []

    // ESTILO BASE: géneros del perfil + intención detectada
    const genres = intent.genre?.length
      ? intent.genre
      : profile.genres.slice(0, 2)
    parts.push(genres.join(', '))

    // EMOCIONES: del perfil + las de la intención actual
    const allEmotions = [
      ...new Set([
        ...intent.emotion.map(e => String(e)),
        ...profile.emotions.map(e => String(e)).slice(0, 2),
      ])
    ]
    if (allEmotions.length > 0) {
      parts.push(allEmotions.join(', '))
    }

    // BPM Y TONALIDAD
    const bpm = this.resolveBpm(intent, profile, patterns)
    const key = this.resolveKey(intent, profile, patterns)
    parts.push(`${bpm} BPM, ${key}`)

    // ESTÉTICA del perfil
    if (profile.aesthetics.length > 0) {
      parts.push(profile.aesthetics.slice(0, 2).join(', '))
    }

    // REFERENCIAS sonoras del perfil
    if (profile.references && profile.references.length > 0) {
      const refs = profile.references
        .slice(0, 2)
        .map(r => `${r.artist} (${r.elements.slice(0, 2).join(', ')})`)
        .join('; ')
      parts.push(`influenced by ${refs}`)
    }

    // PATRONES VALIDADOS por feedback histórico (el oro de Pixel)
    if (patterns.validated.length > 0) {
      parts.push(patterns.validated.slice(0, 3).join(', '))
    }

    // PATRONES RECHAZADOS (lo que Pixel aprendió a evitar)
    if (patterns.avoided.length > 0) {
      parts.push(`avoid: ${patterns.avoided.slice(0, 2).join(', ')}`)
    }

    // NARRATIVA del perfil si existe
    if (profile.narrative) {
      // Solo las primeras palabras — ACE-Step prefiere prompts concisos
      const narrativeSnippet = profile.narrative.split(' ').slice(0, 8).join(' ')
      parts.push(narrativeSnippet)
    }

    // SOLICITUD ESPECÍFICA del usuario (siempre al final, máxima especificidad)
    parts.push(userPrompt)

    return parts.join(', ')
  }

  // ─── Estructura de secciones ──────────────────────────────────────────────
  // Esto conecta directamente con son1k-heart/pipeline.py

  private buildSectionStructure(
    userPrompt:  string,
    profile:     ArtistProfile,
    intent:      CreativeIntent,
    duration:    number,
    patterns:    FeedbackPatterns,
  ): SectionConfig[] {

    // Estructura base según duración (espejo de plan_sections en pipeline.py)
    const baseStructure = duration <= 90
      ? this.shortStructure(duration)
      : this.fullStructure(duration)

    // Enriquecer cada sección con contexto del perfil
    return baseStructure.map(section => ({
      ...section,
      prompt: this.buildSectionPrompt(section, userPrompt, profile, intent, patterns),
    }))
  }

  private shortStructure(duration: number): Omit<SectionConfig, 'prompt'>[] {
    return [
      { type: 'intro',   duration: duration * 0.10, energy: 0.4 },
      { type: 'verse',   duration: duration * 0.30, energy: 0.6 },
      { type: 'chorus',  duration: duration * 0.35, energy: 0.9 },
      { type: 'verse',   duration: duration * 0.15, energy: 0.6 },
      { type: 'outro',   duration: duration * 0.10, energy: 0.3 },
    ]
  }

  private fullStructure(duration: number): Omit<SectionConfig, 'prompt'>[] {
    const base = duration / 180 // normalizar a 3 minutos
    return [
      { type: 'intro',      duration: 15 * base, energy: 0.4 },
      { type: 'verse',      duration: 25 * base, energy: 0.6 },
      { type: 'pre_chorus', duration: 12 * base, energy: 0.7 },
      { type: 'chorus',     duration: 25 * base, energy: 0.9 },
      { type: 'verse',      duration: 25 * base, energy: 0.6 },
      { type: 'pre_chorus', duration: 12 * base, energy: 0.7 },
      { type: 'chorus',     duration: 25 * base, energy: 0.9 },
      { type: 'bridge',     duration: 20 * base, energy: 0.75 },
      { type: 'chorus',     duration: 25 * base, energy: 1.0 },
      { type: 'outro',      duration: 15 * base, energy: 0.3 },
    ]
  }

  private buildSectionPrompt(
    section:     Omit<SectionConfig, 'prompt'>,
    userPrompt:  string,
    profile:     ArtistProfile,
    intent:      CreativeIntent,
    patterns:    FeedbackPatterns,
  ): string {

    // Modificadores específicos por tipo de sección
    const sectionModifiers: Record<string, string> = {
      intro:      'atmospheric buildup, sparse arrangement, tension building',
      verse:      'groove, storytelling energy, restrained but present',
      pre_chorus: 'rising tension, harmonic build, anticipation',
      chorus:     'full energy, hook, maximum emotional impact, memorable',
      bridge:     'contrast, unexpected harmonic shift, emotional release',
      outro:      'resolution, fade, satisfying conclusion',
    }

    const modifier = sectionModifiers[section.type] ?? ''
    const energyDesc = section.energy > 0.8 ? 'high energy' : section.energy > 0.5 ? 'mid energy' : 'low energy'

    // Incorporar patrones validados solo en secciones de alta energía
    const validatedContext = section.energy > 0.7 && patterns.validated.length > 0
      ? patterns.validated.slice(0, 2).join(', ')
      : ''

    const parts = [
      ...profile.genres.slice(0, 1),
      energyDesc,
      modifier,
      validatedContext,
      userPrompt,
    ].filter(Boolean)

    return parts.join(', ')
  }

  // ─── Extracción de patrones de feedback ───────────────────────────────────
  // El corazón del sistema de aprendizaje de identidad

  private extractFeedbackPatterns(memories: MemoryEntry[]): FeedbackPatterns {
    const validated: string[] = []
    const avoided:   string[] = []
    const bpmVotes:  number[] = []
    const keyVotes:  string[] = []

    for (const memory of memories) {
      if (!memory.context) continue

      const ctx = memory.context as Record<string, unknown>

      // Patrones de feedback positivo (score > 0.7)
      if (typeof ctx['feedbackScore'] === 'number' && ctx['feedbackScore'] > 0.7) {
        // Extraer características del track que gustó
        if (typeof ctx['bpm'] === 'number') bpmVotes.push(ctx['bpm'])
        if (typeof ctx['key'] === 'string') keyVotes.push(ctx['key'])
        if (Array.isArray(ctx['productionTags'])) {
          validated.push(...(ctx['productionTags'] as string[]))
        }
      }

      // Patrones de feedback negativo (score < 0.3)
      if (typeof ctx['feedbackScore'] === 'number' && ctx['feedbackScore'] < 0.3) {
        if (Array.isArray(ctx['productionTags'])) {
          avoided.push(...(ctx['productionTags'] as string[]))
        }
      }
    }

    // Calcular BPM tendencia (promedio ponderado de los últimos 10 validados)
    const bpmTendency = bpmVotes.length > 0
      ? Math.round(bpmVotes.slice(-10).reduce((a, b) => a + b, 0) / Math.min(bpmVotes.length, 10))
      : null

    // Tonalidad más frecuente en feedback positivo
    const keyTendency = keyVotes.length > 0
      ? this.mostFrequent(keyVotes)
      : null

    // Deduplicar y ordenar por frecuencia
    return {
      validated:   this.deduplicateByFrequency(validated).slice(0, 8),
      avoided:     this.deduplicateByFrequency(avoided).slice(0, 5),
      bpmTendency,
      keyTendency,
    }
  }

  // ─── Resolución de parámetros musicales ──────────────────────────────────

  private resolveBpm(
    intent:   CreativeIntent,
    profile:  ArtistProfile,
    patterns: FeedbackPatterns,
  ): number {
    // Prioridad: 1. intención explícita, 2. patrón de feedback, 3. perfil
    if (intent.bpm && intent.bpm > 0) return intent.bpm
    if (patterns.bpmTendency) return patterns.bpmTendency
    return profile.bpmRange.preferred
  }

  private resolveKey(
    intent:   CreativeIntent,
    profile:  ArtistProfile,
    patterns: FeedbackPatterns,
  ): string {
    // Prioridad: 1. patrón de feedback (el usuario lo ha validado más), 2. perfil
    if (patterns.keyTendency) return patterns.keyTendency

    // Inferir del perfil por emociones dominantes
    const emotions = intent.emotion.map(e => String(e))
    if (emotions.some(e => ['melancholy', 'sadness', 'rebellion', 'dark'].includes(e))) {
      return 'Dm'  // menor oscuro, coherente con la estética Son1kVerse
    }
    if (emotions.some(e => ['joy', 'excitement', 'energy'].includes(e))) {
      return 'C'
    }

    return 'Am'  // fallback: menor natural, funciona con synthwave
  }

  private resolveDuration(intent: CreativeIntent): number {
    // Por defecto 3 minutos, ajustable por intención
    if (intent.urgency === 'low') return 210    // 3:30
    if (intent.urgency === 'high') return 120   // 2:00 — demo rápido
    return 180                                   // 3:00
  }

  // ─── Firma de identidad ───────────────────────────────────────────────────

  private buildIdentitySignature(
    profile:  ArtistProfile,
    intent:   CreativeIntent,
    patterns: FeedbackPatterns,
  ): IdentitySignature {
    return {
      dominantEmotions: [
        ...intent.emotion.map(e => String(e)).slice(0, 3),
        ...profile.emotions.map(e => String(e)).slice(0, 2),
      ].filter((v, i, a) => a.indexOf(v) === i),

      productionHabits: patterns.validated.slice(0, 5),
      avoidedPatterns:  patterns.avoided.slice(0, 3),
      bpmTendency:      patterns.bpmTendency ?? profile.bpmRange.preferred,
      keyTendency:      patterns.keyTendency ?? 'Am',
      narrativeTheme:   profile.narrative ?? intent.narrative ?? '',
    }
  }

  // ─── Helpers ──────────────────────────────────────────────────────────────

  private deduplicateByFrequency(items: string[]): string[] {
    const freq = new Map<string, number>()
    for (const item of items) {
      freq.set(item, (freq.get(item) ?? 0) + 1)
    }
    return [...freq.entries()]
      .sort((a, b) => b[1] - a[1])
      .map(([item]) => item)
  }

  private mostFrequent(items: string[]): string {
    const freq = new Map<string, number>()
    for (const item of items) {
      freq.set(item, (freq.get(item) ?? 0) + 1)
    }
    let max = 0
    let result = items[0] ?? 'Am'
    for (const [item, count] of freq.entries()) {
      if (count > max) { max = count; result = item }
    }
    return result
  }
}

// ─── Tipos internos ───────────────────────────────────────────────────────────

interface FeedbackPatterns {
  validated:   string[]       // producción que el usuario valida
  avoided:     string[]       // producción que el usuario rechaza
  bpmTendency: number | null  // BPM hacia el que gravita
  keyTendency: string | null  // tonalidad preferida por feedback
}
