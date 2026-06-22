// ─── SON1KVERSE — Embedding Service ──────────────────────────────────────────
// MVP: embeddings simples basados en TF-IDF local.
// Migración futura: reemplazar embed() con llamada a text-embedding-ada-002
// o nomic-embed-text en Ollama — el resto del código no cambia.

import type { IEmbeddingService } from '../core/interfaces.js'

export class EmbeddingService implements IEmbeddingService {
  // Cosine similarity entre dos vectores
  similarity(a: number[], b: number[]): number {
    if (a.length !== b.length || a.length === 0) return 0
    let dot = 0, normA = 0, normB = 0
    for (let i = 0; i < a.length; i++) {
      dot   += (a[i] ?? 0) * (b[i] ?? 0)
      normA += (a[i] ?? 0) ** 2
      normB += (b[i] ?? 0) ** 2
    }
    if (normA === 0 || normB === 0) return 0
    return dot / (Math.sqrt(normA) * Math.sqrt(normB))
  }

  // Embedding local basado en bag-of-words normalizado
  // Para producción: reemplazar por llamada a OpenAI o Ollama nomic-embed-text
  async embed(text: string): Promise<number[]> {
    const tokens = this.tokenize(text)
    const vocab  = this.buildVocab(tokens)
    const vector = new Array<number>(vocab.size).fill(0)
    const vocabArr = [...vocab]

    for (const token of tokens) {
      const idx = vocabArr.indexOf(token)
      if (idx !== -1) vector[idx] = (vector[idx] ?? 0) + 1
    }

    // Normalizar
    const norm = Math.sqrt(vector.reduce((sum, v) => sum + v ** 2, 0))
    return norm === 0 ? vector : vector.map(v => v / norm)
  }

  findMostSimilar(
    query: number[],
    candidates: Array<{ id: string; embedding: number[] }>,
    limit = 10,
  ): Array<{ id: string; score: number }> {
    return candidates
      .map(c => ({ id: c.id, score: this.similarity(query, c.embedding) }))
      .filter(c => c.score > 0.1)
      .sort((a, b) => b.score - a.score)
      .slice(0, limit)
  }

  private tokenize(text: string): string[] {
    return text
      .toLowerCase()
      .replace(/[^\w\s]/g, ' ')
      .split(/\s+/)
      .filter(t => t.length > 2)
  }

  private buildVocab(tokens: string[]): Set<string> {
    return new Set(tokens)
  }
}
