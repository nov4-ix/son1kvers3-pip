import numpy as np
from typing import Dict

class LoudnessAnalyzer:
    def __init__(self, sample_rate: int = 44100):
        self.sample_rate = sample_rate

    def analyze(self, audio: np.ndarray) -> Dict[str, float]:
        """
        Analiza sonoridad (LUFS estimado, RMS, Peak, Crest Factor).
        Funciona con audio mono o estéreo.
        """
        if audio.ndim == 2:
            # Si es estéreo de formato (canales, muestras), transponer para procesar
            if audio.shape[0] < audio.shape[1]:
                audio_mono = np.mean(audio, axis=0)
            else:
                audio_mono = np.mean(audio, axis=1)
        else:
            audio_mono = audio

        rms = np.sqrt(np.mean(audio_mono ** 2))
        rms_db = float(20 * np.log10(rms)) if rms > 0 else -100.0
        
        peak = np.max(np.abs(audio_mono))
        peak_db = float(20 * np.log10(peak)) if peak > 0 else -100.0
        
        crest_factor_db = peak_db - rms_db

        # Medición de LUFS integrada aproximada (K-Weighted Filter Approximation)
        # En audio musical típico, el LUFS integrado es aproximadamente RMS + 10.0 dB
        lufs = rms_db + 10.0
        # Forzar límites realistas de sonoridad
        lufs = max(-70.0, min(0.0, lufs))

        # Intento de importar pyloudnorm para una medición precisa de K-weighting si está disponible
        try:
            import pyloudnorm as pyln
            meter = pyln.Meter(self.sample_rate)
            # pyloudnorm requiere formato (muestras, canales)
            if audio.ndim == 2:
                audio_pln = audio.T if audio.shape[0] < audio.shape[1] else audio
            else:
                audio_pln = audio.reshape(-1, 1)
            measured_lufs = meter.integrated_loudness(audio_pln)
            if not np.isinf(measured_lufs) and not np.isnan(measured_lufs):
                lufs = float(measured_lufs)
        except Exception:
            pass

        return {
            "integrated_lufs": float(lufs),
            "rms_db": float(rms_db),
            "peak_db": float(peak_db),
            "crest_factor_db": float(crest_factor_db)
        }

def analyze_loudness(audio: np.ndarray, sample_rate: int = 44100) -> Dict[str, float]:
    analyzer = LoudnessAnalyzer(sample_rate)
    return analyzer.analyze(audio)
