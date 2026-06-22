import numpy as np
from typing import List

def _generate_fade_curve(samples: int, curve_type: str, direction: str) -> np.ndarray:
    if curve_type == "linear":
        if direction == "in":
            return np.linspace(0, 1, samples, dtype=np.float32)
        else:
            return np.linspace(1, 0, samples, dtype=np.float32)
    elif curve_type == "logarithmic":
        if direction == "in":
            curve = np.logspace(-3, 0, samples, dtype=np.float32)
            return curve / curve[-1]
        else:
            curve = np.logspace(0, -3, samples, dtype=np.float32)
            return curve / curve[0]
    else:
        if direction == "in":
            return np.linspace(0, 1, samples, dtype=np.float32)
        else:
            return np.linspace(1, 0, samples, dtype=np.float32)

def crossfade(a: np.ndarray, b: np.ndarray, fade_duration: float, sr: int, curve: str = "logarithmic") -> np.ndarray:
    """
    Realiza un crossfade suave entre dos señales de audio de tipo numpy.
    """
    fade_samples = int(fade_duration * sr)
    
    a_len = a.shape[1] if a.ndim == 2 else len(a)
    b_len = b.shape[1] if b.ndim == 2 else len(b)

    # Asegurar que el fade no exceda la mitad del largo de cada sección
    if fade_samples > a_len or fade_samples > b_len:
        fade_samples = min(a_len // 2, b_len // 2)

    if fade_samples < 1:
        fade_samples = 1

    fade_out = _generate_fade_curve(fade_samples, curve, "out")
    fade_in = _generate_fade_curve(fade_samples, curve, "in")

    # Aplicar raíz cuadrada para equal-power crossfade
    fade_out = np.sqrt(fade_out)
    fade_in = np.sqrt(fade_in)

    a = a.copy().astype(np.float32)
    b = b.copy().astype(np.float32)

    if a.ndim == 2:
        # Estéreo
        a[:, -fade_samples:] *= fade_out
        b[:, :fade_samples] *= fade_in
        overlap = a[:, -fade_samples:] + b[:, :fade_samples]
        combined = np.concatenate([a[:, :-fade_samples], overlap, b[:, fade_samples:]], axis=1)
    else:
        # Mono
        a[-fade_samples:] *= fade_out
        b[:fade_samples] *= fade_in
        overlap = a[-fade_samples:] + b[:fade_samples]
        combined = np.concatenate([a[:-fade_samples], overlap, b[fade_samples:]])

    return combined

def concatenate_sections(sections: List[np.ndarray], sr: int, fade_duration: float = 1.0) -> np.ndarray:
    """
    Concatena múltiples secciones de audio aplicando crossfades.
    """
    if not sections:
        raise ValueError("La lista de secciones de audio no puede estar vacía.")
    
    if len(sections) == 1:
        return sections[0].copy()

    combined = sections[0].copy()
    for i in range(1, len(sections)):
        combined = crossfade(combined, sections[i], fade_duration, sr)

    return combined
