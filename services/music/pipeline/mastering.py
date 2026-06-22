import numpy as np
import logging
from typing import Tuple, Dict
from pipeline.normalization import Normalizer

logger = logging.getLogger(__name__)

class MasteringChain:
    def __init__(self, target_lufs: float = -14.0, true_peak_db: float = -1.0, sample_rate: int = 44100):
        self.sample_rate = sample_rate
        self.target_lufs = target_lufs
        self.true_peak_db = true_peak_db
        self.normalizer = Normalizer(target_lufs, true_peak_db, sample_rate)

    def process(self, audio: np.ndarray) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        Masteriza una señal de audio aplicando:
          1. Normalización de volumen (LUFS objetivo)
          2. Compresión/Limitación final mediante soft-clipping de picos excedentes
        """
        logger.info("Iniciando pipeline de masterización...")
        
        # 1. Normalización
        audio_norm, norm_report = self.normalizer.normalize(audio)
        
        # 2. Limitación multibanda / Dinámica simple (en este caso limitador de pico integrado)
        mastered, limit_report = self._apply_master_limiter(audio_norm)
        
        report = {
            "normalization": norm_report,
            "limiter": limit_report,
            "sample_rate": self.sample_rate,
            "target_lufs": self.target_lufs,
            "true_peak_db": self.true_peak_db
        }
        
        logger.info("Masterización completa.")
        return mastered, report

    def _apply_master_limiter(self, audio: np.ndarray) -> Tuple[np.ndarray, Dict[str, Any]]:
        # Limitador final para asegurar que ningún pico exceda true_peak_db
        true_peak_linear = 10 ** (self.true_peak_db / 20)
        
        peak_before = np.max(np.abs(audio))
        
        if peak_before > true_peak_linear:
            # Soft limiting usando tanh comprimido
            gain_reduction = true_peak_linear / peak_before
            logger.info(f"Limitador Master: Reducción de pico necesaria. Peak: {20*np.log10(peak_before):.1f}dB -> {self.true_peak_db}dB")
            
            # Aplicar soft clipping
            x = audio / peak_before
            audio_limited = np.tanh(x) * true_peak_linear
        else:
            audio_limited = audio
            gain_reduction = 1.0

        peak_after = np.max(np.abs(audio_limited))
        
        return audio_limited, {
            "peak_before_db": float(20 * np.log10(peak_before)) if peak_before > 0 else -100.0,
            "peak_after_db": float(20 * np.log10(peak_after)) if peak_after > 0 else -100.0,
            "gain_reduction_ratio": float(gain_reduction)
        }

def master_audio(audio: np.ndarray, target_lufs: float = -14.0, true_peak_db: float = -1.0, sample_rate: int = 44100) -> Tuple[np.ndarray, Dict[str, Any]]:
    chain = MasteringChain(target_lufs, true_peak_db, sample_rate)
    return chain.process(audio)
