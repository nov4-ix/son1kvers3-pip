from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from models.request_models import GenerateRequest

class BaseMusicProvider(ABC):
    """
    Clase abstracta BaseMusicProvider.
    Define la interfaz unificada que todo proveedor de generación musical debe implementar.
    """

    @abstractmethod
    async def initialize(self) -> None:
        """Inicializa recursos (por ejemplo, pools de conexiones, carga de modelos locales)."""
        pass

    @abstractmethod
    async def health(self) -> bool:
        """Verifica la salud y conectividad del proveedor."""
        pass

    @abstractmethod
    async def generate(self, request: GenerateRequest) -> Dict[str, Any]:
        """
        Ejecuta la generación musical.
        Debe devolver un diccionario con:
          - "temp_audio_path": Ruta al archivo de audio local temporal (.wav)
          - "generation_time": Tiempo que tomó la generación en segundos
          - "metadata": Información adicional del proveedor
        """
        pass

    @abstractmethod
    async def cancel_job(self, job_id: str) -> bool:
        """Cancela un trabajo de generación en ejecución."""
        pass

    @abstractmethod
    async def get_job(self, job_id: str) -> Dict[str, Any]:
        """Consulta el estado de un trabajo de generación."""
        pass

    @abstractmethod
    async def shutdown(self) -> None:
        """Libera recursos y cierra conexiones abiertas."""
        pass
