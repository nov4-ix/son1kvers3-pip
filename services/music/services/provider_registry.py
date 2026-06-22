import logging
from typing import Dict, List, Optional
from providers.base_provider import BaseMusicProvider
from config import settings

logger = logging.getLogger(__name__)

class ProviderRegistry:
    """
    Registro centralizado y dinámico de proveedores de música de SON1KVERS3.
    """

    def __init__(self):
        self._providers: Dict[str, BaseMusicProvider] = {}
        self._default_provider_name: str = settings.DEFAULT_PROVIDER

    def register(self, name: str, provider: BaseMusicProvider) -> None:
        """Registra un nuevo proveedor en el sistema."""
        self._providers[name] = provider
        logger.info(f"Registered provider: '{name}' ({provider.__class__.__name__})")

    def get(self, name: str) -> BaseMusicProvider:
        """Obtiene una instancia de proveedor por su nombre."""
        provider = self._providers.get(name)
        if not provider:
            available = list(self._providers.keys())
            raise ValueError(f"Proveedor '{name}' no encontrado. Disponibles: {available}")
        return provider

    def list(self) -> List[str]:
        """Obtiene la lista de todos los proveedores registrados."""
        return list(self._providers.keys())

    def default_provider(self) -> BaseMusicProvider:
        """Devuelve la instancia del proveedor configurado por defecto."""
        return self.get(self._default_provider_name)

    @property
    def default_name(self) -> str:
        return self._default_provider_name

    async def initialize_all(self) -> None:
        """Inicializa todos los proveedores registrados."""
        for name, provider in self._providers.items():
            try:
                await provider.initialize()
            except Exception as e:
                logger.error(f"Error al inicializar el proveedor '{name}': {e}")

    async def shutdown_all(self) -> None:
        """Apaga y libera recursos de todos los proveedores registrados."""
        for name, provider in self._providers.items():
            try:
                await provider.shutdown()
            except Exception as e:
                logger.error(f"Error al cerrar el proveedor '{name}': {e}")

# Instancia global del registro para inyección y uso centralizado
provider_registry = ProviderRegistry()
