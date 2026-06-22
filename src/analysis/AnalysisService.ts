// ─── SON1KVERSE — Analysis Service ───────────────────────────────────────────
// Convierte lenguaje humano en CreativeIntent estructurado.
// Usa el proveedor configurado (OpenRouter / Ollama) para el análisis.

import type { IAnalysisService } from '../core/interfaces.js'
import type { ArtistProfile, CreativeIntent } from '../core/types.js'
import { AgentType, ArtifactType, Emotion } from '../core/types.js'
import { AnalysisFailedError } from '../core/errors.js'
import { eventBus, SystemEvent } from '../core/events.js'
import { config } from '../config/index.js'
import { buildPixelPrompt } from '../orchestration/PixelPrompt.js'

// El proveedor se inyecta para evitar acoplamiento
interface LLMProvider {
  complete(prompt: string, options?: { systemPrompt?: string }): Promise<string>
}

export class AnalysisService implements IAnalysisService {
  constructor(private readonly provider: LLMProvider) {}

  async analyze(prompt: string, profile: ArtistProfile): Promise<CreativeIntent> {
    const systemPrompt = this.buildSystemPrompt(profile)
    const userPrompt   = this.buildAnalysisPrompt(prompt)

    let raw: string
    try {
      raw = await this.provider.complete(userPrompt, { systemPrompt })
    } catch (err) {
      // Fallback: análisis heurístico local si el provider falla
      console.warn('[AnalysisService] Provider falló, usando análisis heurístico')
      return this.heuristicAnalysis(prompt, profile)
    }

    const intent = this.parseIntent(raw, prompt, profile)
    eventBus.emit(SystemEvent.INTENT_ANALYZED, { intent, profileId: profile.id })
    return intent
  }

  async detectEmotion(text: string): Promise<string[]> {
    const lower  = text.toLowerCase()
    const found: string[] = []
    const map: Record<string, string[]> = {
      [Emotion.NOSTALGIA]:        ['nostalgia', 'nostálgico', 'recuerdo', 'antes', 'pasado', 'extraño', 'añoro'],
      [Emotion.MELANCHOLY]:       ['melancolía', 'melancólico', 'tristeza', 'triste', 'soledad', 'oscuro', 'melancholy', 'sad', 'dolor', 'sufr'],
      [Emotion.HOPE]:             ['esperanza', 'futuro', 'posible', 'luz', 'hope', 'nuevo', 'amanecer'],
      [Emotion.REBELLION]:        ['rebeldía', 'rebelde', 'resistencia', 'romper', 'libre', 'rebel', 'lucha', 'resistir', 'acto'],
      [Emotion.DIGITAL_SOLITUDE]: ['digital', 'virtual', 'pantalla', 'algoritmo', 'datos', 'cyber', 'soledad digital', 'código'],
      [Emotion.TRANSCENDENCE]:    ['trascendencia', 'infinito', 'cosmos', 'más allá', 'eterno', 'vibración'],
      [Emotion.JOY]:              ['alegría', 'feliz', 'celebrar', 'joy', 'happy', 'fiesta'],
      [Emotion.ANGER]:            ['rabia', 'enojo', 'furia', 'anger', 'rage', 'odio', 'destroz'],
      [Emotion.LONGING]:          ['anhelo', 'deseo', 'querer', 'buscar', 'longing', 'lejos', 'perdido'],
      [Emotion.EUPHORIA]:         ['euforia', 'adrenalina', 'intenso', 'euphoria', 'alive', 'vivo'],
    }
    for (const [emotion, keywords] of Object.entries(map)) {
      if (keywords.some(k => lower.includes(k))) found.push(emotion)
    }
    return found.length > 0 ? found : [Emotion.MELANCHOLY]
  }

  async inferGenre(prompt: string, profile: ArtistProfile): Promise<string[]> {
    const lower   = prompt.toLowerCase()
    const genres  = [...profile.genres]
    const genreMap: Record<string, string[]> = {
      synthwave:    ['synthwave', 'retro', 'años 80', '80s', 'neon'],
      cyberpunk:    ['cyberpunk', 'futuro', 'digital', 'tech', 'neon'],
      'dark pop':   ['oscuro', 'dark', 'sombrío', 'pop oscuro'],
      ambient:      ['ambiente', 'paisaje', 'soundscape', 'ambiental', 'instrumental'],
      'lo-fi':      ['lo-fi', 'chill', 'relajado', 'estudio'],
    }
    for (const [genre, keywords] of Object.entries(genreMap)) {
      if (keywords.some(k => lower.includes(k)) && !genres.includes(genre)) {
        genres.unshift(genre)
      }
    }
    return genres.slice(0, 4)
  }

  async detectUrgency(text: string): Promise<'low' | 'medium' | 'high'> {
    const lower = text.toLowerCase()
    if (['urgente', 'rápido', 'ya', 'ahora', 'hoy', 'inmediato'].some(w => lower.includes(w)))
      return 'high'
    if (['necesito', 'quiero', 'hacer', 'crear'].some(w => lower.includes(w)))
      return 'medium'
    return 'low'
  }

  // ─── Private ───────────────────────────────────────────────────────────────

  private buildSystemPrompt(profile: ArtistProfile): string {
    const base = buildPixelPrompt({
      alias:      profile.alias,
      genres:     profile.genres,
      aesthetics: profile.aesthetics,
      ...(profile.narrative ? { narrative: profile.narrative } : {}),
      emotions:   profile.emotions as string[],
    })

    return base + `

## TU TAREA AHORA
Analiza la solicitud creativa del artista y responde SOLO con JSON válido.
Sin markdown, sin explicación, sin texto extra. Solo el JSON:
{
  "type": "lyrics|music|visual|strategy",
  "emotions": ["emotion1", "emotion2"],
  "genre": ["genre1"],
  "bpm": 120,
  "narrative": "descripción breve en primera persona desde la perspectiva del artista",
  "urgency": "low|medium|high",
  "outputFormat": "lyrics|music_prompt|visual_prompt|hook|strategy",
  "confidence": 0.9
}`
  }

  private buildAnalysisPrompt(prompt: string): string {
    return `Analiza esta solicitud creativa: "${prompt}"`
  }

  private parseIntent(raw: string, originalPrompt: string, profile: ArtistProfile): CreativeIntent {
    try {
      const clean   = raw.replace(/```json\n?|```\n?/g, '').trim()
      const parsed  = JSON.parse(clean) as Partial<CreativeIntent>
      return {
        type:           (parsed.type as AgentType) ?? AgentType.LYRICS,
        emotion:        (parsed.emotion ?? []) as Emotion[],
        genre:          parsed.genre ?? profile.genres.slice(0, 2),
        bpm:            parsed.bpm ?? profile.bpmRange.preferred,
        ...(parsed.narrative ? { narrative: parsed.narrative } : {}),
        urgency:        parsed.urgency ?? 'medium',
        outputFormat:   parsed.outputFormat as ArtifactType,
        rawPrompt:      originalPrompt,
        profileContext: { genres: profile.genres, aesthetics: profile.aesthetics },
        confidence:     typeof parsed.confidence === 'number' ? parsed.confidence : 0.7,
      }
    } catch {
      throw new AnalysisFailedError('No se pudo parsear la respuesta del LLM')
    }
  }

  // Análisis heurístico local — no requiere API
  private async heuristicAnalysis(prompt: string, profile: ArtistProfile): Promise<CreativeIntent> {
    const lower    = prompt.toLowerCase()
    const emotions = await this.detectEmotion(prompt)
    const genre    = await this.inferGenre(prompt, profile)
    const urgency  = await this.detectUrgency(prompt)

    // Detectar tipo por keywords — orden importa: lyrics primero
    let type = AgentType.LYRICS

    // Si menciona explícitamente música/audio/beat SIN mencionar letra/escribir
    const musicWords  = ['música', 'beat', 'instrumental', 'audio', 'sonido', 'track', 'canción', 'song', 'music']
    const lyricsWords = ['letra', 'letras', 'escribe', 'hook', 'verso', 'coro', 'bridge', 'lyric', 'escribir']
    const visualWords = ['imagen', 'visual', 'portada', 'logo', 'diseño', 'foto', 'cover', 'art']
    const stratWords  = ['estrategia', 'marketing', 'post', 'contenido', 'redes', 'publicar', 'campaña']

    const hasLyrics  = lyricsWords.some(w => lower.includes(w))
    const hasMusic   = musicWords.some(w => lower.includes(w))
    const hasVisual  = visualWords.some(w => lower.includes(w))
    const hasStrat   = stratWords.some(w => lower.includes(w))

    if (hasStrat)                    type = AgentType.STRATEGY
    else if (hasVisual)              type = AgentType.VISUAL
    else if (hasLyrics)              type = AgentType.LYRICS
    else if (hasMusic && !hasLyrics) type = AgentType.MUSIC
    // default: LYRICS (cuando hay duda, el artista quiere texto)

    return {
      type,
      emotion:   emotions as Emotion[],
      genre,
      bpm:       profile.bpmRange.preferred,
      urgency,
      rawPrompt: prompt,
      profileContext: { genres: profile.genres },
      confidence: 0.5,
    }
  }
}
