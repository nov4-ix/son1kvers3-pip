// ─── SON1KVERSE — Core Types ──────────────────────────────────────────────────
// Este módulo es el lenguaje común del sistema.
// NUNCA importar desde otros módulos internos aquí.

// ─── Enums ───────────────────────────────────────────────────────────────────

export enum MemoryType {
  LYRICS          = 'lyrics',
  MUSIC_PROMPT    = 'music_prompt',
  VISUAL_CONCEPT  = 'visual_concept',
  STRATEGY        = 'strategy',
  FEEDBACK        = 'feedback',
  PATTERN         = 'pattern',
  REFERENCE       = 'reference',
}

export enum ArtifactType {
  LYRICS         = 'lyrics',
  MUSIC_PROMPT   = 'music_prompt',
  AUDIO_URL      = 'audio_url',
  VISUAL_PROMPT  = 'visual_prompt',
  IMAGE_URL      = 'image_url',
  STRATEGY       = 'strategy',
  HOOK           = 'hook',
}

export enum AgentType {
  LYRICS    = 'lyrics',
  MUSIC     = 'music',
  VISUAL    = 'visual',
  STRATEGY  = 'strategy',
  MEMORY    = 'memory',
}

export enum ProviderType {
  MOCK       = 'mock',
  OPENAI       = 'openai',
  OPENROUTER   = 'openrouter',
  OLLAMA       = 'ollama',
  MUSICGEN     = 'musicgen',
  STABLE_AUDIO = 'stable_audio',
  SUNO         = 'suno',
}

export enum Emotion {
  NOSTALGIA        = 'nostalgia',
  MELANCHOLY       = 'melancholy',
  HOPE             = 'hope',
  REBELLION        = 'rebellion',
  DIGITAL_SOLITUDE = 'digital_solitude',
  TRANSCENDENCE    = 'transcendence',
  JOY              = 'joy',
  ANGER            = 'anger',
  LONGING          = 'longing',
  EUPHORIA         = 'euphoria',
}

export enum SessionStatus {
  ACTIVE    = 'active',
  COMPLETED = 'completed',
  ABANDONED = 'abandoned',
}

// ─── Domain Types ─────────────────────────────────────────────────────────────

export type BpmRange = {
  min:       number
  max:       number
  preferred: number
}

export type MusicReference = {
  artist:   string
  track?:   string
  album?:   string
  elements: string[] // qué tomar de esa referencia: "el reverb largo", "el hook melancólico"
}

export type BrandingConfig = {
  colors?:     string[]
  fonts?:      string[]
  keywords:    string[]
  mood:        string
  visualStyle?: string
}

// ─── Artist Profile ───────────────────────────────────────────────────────────

export type ArtistProfile = {
  id:             string
  userId:         string
  alias:          string
  genres:         string[]
  bpmRange:       BpmRange
  aesthetics:     string[]
  references:     MusicReference[]
  recurringWords: string[]
  emotions:       Emotion[]
  narrative?:     string
  vocalStyle?:    string
  branding?:      BrandingConfig
  createdAt:      Date
  updatedAt:      Date
}

// ─── Memory ───────────────────────────────────────────────────────────────────

export type MemoryEntry = {
  id:         string
  profileId:  string
  type:       MemoryType
  content:    string
  context?:   Record<string, unknown>
  embedding?: number[]
  score:      number   // 0.0 a 1.0 — relevancia aprendida
  tags?:      string[]
  sessionId?: string
  createdAt:  Date
  updatedAt:  Date
}

// ─── Creative Intent — Lo que Pixel analiza antes de actuar ──────────────────

export type CreativeIntent = {
  type:           AgentType
  emotion:        Emotion[]
  genre?:         string[]
  bpm?:           number
  narrative?:     string
  urgency:        'low' | 'medium' | 'high'
  outputFormat?:  ArtifactType
  rawPrompt:      string
  profileContext?: Partial<ArtistProfile>
  confidence:     number // 0.0 a 1.0
}

// ─── Creative Result ──────────────────────────────────────────────────────────

export type CreativeResult = {
  id:           string
  type:         ArtifactType
  content:      string | Record<string, unknown>
  agentUsed:    AgentType
  modelUsed:    string
  providerUsed: ProviderType
  prompt:       string
  intent:       CreativeIntent
  metadata?:    Record<string, unknown>
  createdAt:    Date
}

// ─── Agent Context — Lo que recibe cada agente al ejecutarse ─────────────────

export type AgentContext = {
  intent:    CreativeIntent
  profile:   ArtistProfile
  memories:  MemoryEntry[]
  sessionId: string
}

// ─── Feedback ─────────────────────────────────────────────────────────────────

export type Feedback = {
  artifactId: string
  score:      number  // 0.0 = malo, 1.0 = perfecto
  note?:      string
  tags?:      string[]
}

// ─── Orchestration Request ────────────────────────────────────────────────────

export type OrchestrationRequest = {
  prompt:    string
  profileId: string
  sessionId: string
  options?: {
    forceAgent?:    AgentType
    forceProvider?: ProviderType
    forceModel?:    string
  }
}

// ─── Routing Rule — Sistema extensible sin hardcodeo ─────────────────────────

export type RoutingRule = {
  name:      string
  condition: (intent: CreativeIntent) => boolean
  agent:     AgentType
  provider:  ProviderType
  model:     string
  priority:  number  // mayor número = mayor prioridad
}

// ─── Provider Config ──────────────────────────────────────────────────────────

export type ProviderConfig = {
  apiKey?:     string
  baseUrl?:    string
  model?:      string
  timeout?:    number
  maxRetries?: number
}

// ─── Completion Options ───────────────────────────────────────────────────────

export type CompletionOptions = {
  temperature?:  number
  maxTokens?:    number
  systemPrompt?: string
  [key: string]: unknown
}
