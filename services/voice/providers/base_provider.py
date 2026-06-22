"""
Proveedor base abstracto para síntesis y clonado de voz.
Todos los proveedores de voice deben implementar esta interfaz.
"""
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any


class BaseVoiceProvider(ABC):
    """Contrato que todo proveedor de voice debe cumplir."""

    @abstractmethod
    async def initialize(self) -> None:
        """Inicializa conexiones, carga de modelos, etc."""

    @abstractmethod
    async def synthesize(
        self,
        text: str,
        voice_id: Optional[str],
        language: str,
        settings: Dict[str, Any],
    ) -> str:
        """
        Sintetiza voz a partir de texto.
        Devuelve la ruta absoluta del archivo de audio generado.
        """

    async def clone_voice(
        self,
        sample_path: str,
        voice_name: str,
        metadata: Dict[str, Any],
    ) -> str:
        """
        Registra/clona una voz a partir de una muestra de audio.
        Devuelve el voice_id asignado por el proveedor.
        Lanza NotImplementedError si el proveedor no soporta clonado.
        """
        raise NotImplementedError(f"{self.__class__.__name__} no soporta clonado de voz.")

    @abstractmethod
    async def is_connected(self) -> bool:
        """Verifica que el proveedor está disponible."""

    async def shutdown(self) -> None:
        """Libera recursos (opcional)."""
