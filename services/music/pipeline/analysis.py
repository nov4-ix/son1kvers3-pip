import numpy as np
import logging
from typing import Dict, Tuple, Any

logger = logging.getLogger(__name__)

KEY_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

# Perfiles mayor y menor estándar para detección tonal
KEY_PROFILES = {
    "major": np.array([1, 0, 1, 0, 1, 1, 0, 1, 0, 1, 0, 1], dtype=np.float32),
    "minor": np.array([1, 0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 0], dtype=np.float32),
}

class AudioAnalyzer:
    def __init__(self, sample_rate: int = 44100):
        self.sample_rate = sample_rate

    def analyze(self, audio: np.ndarray) -> Dict[str, Any]:
        """
        Ejecuta el análisis completo del audio.
        Devuelve información sobre Key, BPM y métricas espectrales.
        """
        analysis_result = {
            "key": "Unknown",
            "key_confidence": 0.0,
            "mode": "unknown",
            "bpm": 120.0,
            "bpm_confidence": 0.0,
            "spectral_metrics": {}
        }

        if audio.ndim == 2:
            # Si es estéreo, promediar a mono para el análisis
            if audio.shape[0] < audio.shape[1]:
                audio_mono = np.mean(audio, axis=0)
            else:
                audio_mono = np.mean(audio, axis=1)
        else:
            audio_mono = audio

        audio_mono = audio_mono.astype(np.float32)

        # 1. Intentar importar librosa para análisis avanzado
        try:
            import librosa
            
            # --- Key Detection ---
            try:
                chroma = librosa.feature.chroma_stft(
                    y=audio_mono, sr=self.sample_rate, n_fft=4096, hop_length=1024, norm=2
                )
                chroma_mean = np.mean(chroma, axis=1)
                
                scores = []
                for shift in range(12):
                    major_score = np.sum(chroma_mean * np.roll(KEY_PROFILES["major"], shift))
                    minor_score = np.sum(chroma_mean * np.roll(KEY_PROFILES["minor"], shift))
                    scores.append((major_score, "major", shift))
                    scores.append((minor_score, "minor", shift))
                
                scores.sort(reverse=True, key=lambda x: x[0])
                best_score, best_mode, best_shift = scores[0]
                
                # Calcular confianza
                min_score = min(s[0] for s in scores)
                max_score = max(s[0] for s in scores)
                confidence = (best_score - min_score) / (max_score - min_score + 1e-8)
                
                analysis_result["key"] = KEY_NAMES[best_shift]
                analysis_result["key_confidence"] = float(confidence)
                analysis_result["mode"] = best_mode
            except Exception as e:
                logger.warning(f"Error en detección tonal (librosa): {e}")

            # --- BPM Detection ---
            try:
                onset_env = librosa.onset.onset_strength(y=audio_mono, sr=self.sample_rate, hop_length=512)
                tempo, _ = librosa.beat.beat_track(
                    onset_envelope=onset_env,
                    sr=self.sample_rate,
                    hop_length=512,
                    min_tempo=60.0,
                    max_tempo=200.0,
                )
                if isinstance(tempo, np.ndarray):
                    tempo = float(tempo[0]) if len(tempo) > 0 else 120.0
                
                analysis_result["bpm"] = float(tempo)
                analysis_result["bpm_confidence"] = 0.8  # Confianza base alta si librosa rastrea
            except Exception as e:
                logger.warning(f"Error en detección de BPM (librosa): {e}")

            # --- Spectral Analysis ---
            try:
                centroid = librosa.feature.spectral_centroid(y=audio_mono, sr=self.sample_rate)
                bandwidth = librosa.feature.spectral_bandwidth(y=audio_mono, sr=self.sample_rate)
                flatness = librosa.feature.spectral_flatness(y=audio_mono)
                
                analysis_result["spectral_metrics"] = {
                    "mean_spectral_centroid": float(np.mean(centroid)),
                    "mean_spectral_bandwidth": float(np.mean(bandwidth)),
                    "mean_spectral_flatness": float(np.mean(flatness))
                }
            except Exception as e:
                logger.warning(f"Error en análisis espectral (librosa): {e}")

        except ImportError:
            logger.warning("⚠ librosa no disponible. Usando fallbacks heurísticos para análisis de audio.")
            # Fallback simple
            analysis_result["key"] = "C"
            analysis_result["mode"] = "major"
            analysis_result["bpm"] = 120.0
            analysis_result["spectral_metrics"] = {
                "note": "librosa no instalado. Resultados simplificados."
            }

        return analysis_result

def analyze_audio(audio: np.ndarray, sample_rate: int = 44100) -> Dict[str, Any]:
    analyzer = AudioAnalyzer(sample_rate)
    return analyzer.analyze(audio)
