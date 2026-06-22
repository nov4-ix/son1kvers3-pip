import numpy as np
from typing import Tuple, Dict
from pipeline.loudness import analyze_loudness

class Normalizer:
    def __init__(self, target_lufs: float = -14.0, true_peak_db: float = -1.0, sample_rate: int = 44100):
        self.target_lufs = target_lufs
        self.true_peak_db = true_peak_db
        self.sample_rate = sample_rate

    def normalize(self, audio: np.ndarray) -> Tuple[np.ndarray, Dict[str, float]]:
        """
        Normaliza el audio al LUFS objetivo y aplica limitador de pico máximo.
        """
        # 1. Medir sonoridad actual
        metrics = analyze_loudness(audio, self.sample_rate)
        current_lufs = metrics["integrated_lufs"]

        # Evitar valores inválidos
        if np.isinf(current_lufs) or np.isnan(current_lufs) or current_lufs <= -70.0:
            current_lufs = -23.0

        # 2. Calcular ganancia necesaria
        gain_db = self.target_lufs - current_lufs
        gain_linear = 10 ** (gain_db / 20)

        # 3. Aplicar ganancia
        normalized = audio * gain_linear

        # 4. Limitador True Peak
        normalized = self._apply_limiting(normalized)

        # 5. Medición final
        final_metrics = analyze_loudness(normalized, self.sample_rate)

        report = {
            "input_lufs": float(current_lufs),
            "target_lufs": float(self.target_lufs),
            "gain_applied_db": float(gain_db),
            "output_lufs": float(final_metrics["integrated_lufs"]),
            "output_peak_db": float(final_metrics["peak_db"])
        }

        return normalized, report

    def _apply_limiting(self, audio: np.ndarray) -> np.ndarray:
        true_peak_linear = 10 ** (self.true_peak_db / 20)
        peak = np.max(np.abs(audio))

        if peak > true_peak_linear:
            # Soft-clipping usando función tangente hiperbólica (tanh)
            # Normaliza temporalmente al pico máximo, aplica compresión suave y vuelve a escalar
            scale = peak / true_peak_linear
            audio_norm = audio / peak
            audio_clipped = np.tanh(audio_norm * scale) / scale
            audio = audio_clipped * true_peak_linear

        return audio

def normalize_audio(audio: np.ndarray, target_lufs: float = -14.0, true_peak_db: float = -1.0, sample_rate: int = 44100) -> Tuple[np.ndarray, Dict[str, float]]:
    normalizer = Normalizer(target_lufs, true_peak_db, sample_rate)
    return normalizer.normalize(audio)
