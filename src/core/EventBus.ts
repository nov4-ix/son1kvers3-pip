// ─── SON1KVERSE — Event Bus (Redis pub/sub) ───────────────────────────────────
// Desacopla agentes y servicios mediante eventos asíncronos.
// Los agentes publican eventos; los consumidores reaccionan sin depender del origen.

import { createClient, type RedisClientType } from 'redis'
import { config } from '../config/index.js'
import type { CreativeResult } from './types.js'
import EventEmitter from 'node:events'

// ─── Tipos de eventos del sistema ─────────────────────────────────────────────

export const CHANNELS = {
  ORCHESTRATION_STARTED:   'son1kverse:orchestration:started',
  ORCHESTRATION_COMPLETED: 'son1kverse:orchestration:completed',
  GENERATION_COMPLETED:    'son1kverse:music:generation:completed',
  VOICE_SYNTHESIS_DONE:    'son1kverse:voice:synthesis:done',
  ANALYTICS_TRACK:         'son1kverse:analytics:track',
  FEEDBACK_RECEIVED:       'son1kverse:feedback:received',
  AGENT_ERROR:             'son1kverse:agent:error',
} as const

export type ChannelName = (typeof CHANNELS)[keyof typeof CHANNELS]

export interface Son1kEvent<T = unknown> {
  channel:   ChannelName
  payload:   T
  timestamp: string
  sessionId?: string
  profileId?: string
}

// ─── EventBus ─────────────────────────────────────────────────────────────────

export class EventBus extends EventEmitter {
  private publisher?:  RedisClientType
  private subscriber?: RedisClientType
  private connected  = false

  async connect(): Promise<void> {
    if (!config.REDIS_URL) {
      this.emit('warn', 'REDIS_URL no configurado — EventBus en modo local (in-process).')
      return
    }

    try {
      this.publisher  = createClient({ url: config.REDIS_URL }) as RedisClientType
      this.subscriber = this.publisher.duplicate() as RedisClientType

      await this.publisher.connect()
      await this.subscriber.connect()

      this.connected = true
      this.emit('connected')
      console.log('⬡ EventBus conectado a Redis:', config.REDIS_URL)
    } catch (err) {
      console.error('EventBus: no se pudo conectar a Redis. Operando en modo local.', err)
    }
  }

  async disconnect(): Promise<void> {
    if (this.publisher)  await this.publisher.quit()
    if (this.subscriber) await this.subscriber.quit()
    this.connected = false
  }

  // ─── Publish ────────────────────────────────────────────────────────────────

  async publish<T>(channel: ChannelName, payload: T, meta?: { sessionId?: string; profileId?: string }): Promise<void> {
    const event: Son1kEvent<T> = {
      channel,
      payload,
      timestamp: new Date().toISOString(),
      ...meta,
    }

    // Siempre emitir localmente (in-process listeners)
    this.emit(channel, event)

    // Si Redis está disponible, publicar también ahí
    if (this.connected && this.publisher) {
      try {
        await this.publisher.publish(channel, JSON.stringify(event))
      } catch (err) {
        console.error('EventBus: error al publicar en Redis:', err)
      }
    }
  }

  // ─── Subscribe ──────────────────────────────────────────────────────────────

  async subscribe<T>(channel: ChannelName, handler: (event: Son1kEvent<T>) => void): Promise<void> {
    // Siempre suscribirse localmente
    this.on(channel, handler)

    // También suscribirse en Redis si está disponible
    if (this.connected && this.subscriber) {
      try {
        await this.subscriber.subscribe(channel, (message) => {
          try {
            const event = JSON.parse(message) as Son1kEvent<T>
            handler(event)
          } catch (err) {
            console.error('EventBus: error al deserializar evento:', err)
          }
        })
      } catch (err) {
        console.error('EventBus: error al suscribirse en Redis:', err)
      }
    }
  }

  isConnected(): boolean { return this.connected }
}

// ─── Instancia global ─────────────────────────────────────────────────────────
export const eventBus = new EventBus()

// ─── Helpers para eventos concretos ──────────────────────────────────────────

export async function emitOrchestrationStarted(
  sessionId: string,
  profileId: string,
  prompt: string,
): Promise<void> {
  await eventBus.publish(CHANNELS.ORCHESTRATION_STARTED, { prompt }, { sessionId, profileId })
}

export async function emitOrchestrationCompleted(
  sessionId: string,
  profileId: string,
  result: CreativeResult,
): Promise<void> {
  await eventBus.publish(CHANNELS.ORCHESTRATION_COMPLETED, result, { sessionId, profileId })
}

export async function emitAgentError(
  sessionId: string,
  error: string,
  agent: string,
): Promise<void> {
  await eventBus.publish(CHANNELS.AGENT_ERROR, { error, agent }, { sessionId })
}

export async function emitAnalyticsTrack(payload: Record<string, unknown>): Promise<void> {
  await eventBus.publish(CHANNELS.ANALYTICS_TRACK, payload)
}
