// ─── SON1KVERSE — Identity Service ───────────────────────────────────────────

import type { IIdentityService } from '../core/interfaces.js'
import type { ArtistProfile, Feedback } from '../core/types.js'
import type { CreateProfileDTO, UpdateProfileDTO } from '../core/contracts.js'
import { ProfileRepository } from '../storage/repositories/ProfileRepository.js'
import { eventBus, SystemEvent } from '../core/events.js'

export class IdentityService implements IIdentityService {
  private readonly repo: ProfileRepository

  constructor() {
    this.repo = new ProfileRepository()
  }

  async createProfile(data: CreateProfileDTO): Promise<ArtistProfile> {
    const profile = await this.repo.create(data)
    eventBus.emit(SystemEvent.PROFILE_CREATED, { profileId: profile.id, alias: profile.alias })
    console.log(`[IdentityService] Perfil creado: ${profile.alias} (${profile.id})`)
    return profile
  }

  async updateProfile(id: string, data: UpdateProfileDTO): Promise<ArtistProfile> {
    const profile = await this.repo.update(id, data)
    eventBus.emit(SystemEvent.PROFILE_UPDATED, { profileId: profile.id, timestamp: new Date() })
    return profile
  }

  async getProfile(id: string): Promise<ArtistProfile> {
    return this.repo.findById(id)
  }

  async getProfileByAlias(alias: string): Promise<ArtistProfile | null> {
    return this.repo.findByAlias(alias)
  }

  // El perfil evoluciona basado en feedback del artista.
  // Si el feedback es positivo (score > 0.7), refuerza los géneros/emociones del artifact.
  // Si es negativo (score < 0.3), los debilita o elimina si son recurrentes.
  async evolveFromFeedback(profileId: string, feedback: Feedback): Promise<void> {
    const profile = await this.repo.findById(profileId)
    const changes: string[] = []

    // Lógica de evolución simple para MVP.
    // TODO: enriquecer con análisis del artifact para extraer géneros/emociones específicos.
    if (feedback.score > 0.7) {
      // Resultado positivo: registrar palabras del feedback note
      if (feedback.note) {
        const words    = feedback.note.toLowerCase().split(/\s+/).filter(w => w.length > 3)
        const updated  = [...new Set([...profile.recurringWords, ...words])].slice(0, 50)
        await this.repo.update(profileId, { recurringWords: updated })
        changes.push('recurringWords')
      }
    }

    if (feedback.tags && feedback.tags.length > 0) {
      // Tags del feedback pueden refinar estética
      const updated = [...new Set([...profile.aesthetics, ...feedback.tags])].slice(0, 30)
      await this.repo.update(profileId, { aesthetics: updated })
      changes.push('aesthetics')
    }

    if (changes.length > 0) {
      eventBus.emit(SystemEvent.PROFILE_EVOLVED, {
        profileId,
        changedFields: changes as (keyof ArtistProfile)[],
        timestamp: new Date(),
      })
    }
  }

  async deleteProfile(id: string): Promise<void> {
    await this.repo.delete(id)
  }
}
