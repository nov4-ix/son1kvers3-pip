"""
Provider Registry para el Voice Service.
Gestiona el ciclo de vida de todos los proveedores registrados.
"""
import logging
from typing import Dict, Optional
from providers.base_provider import BaseVoiceProvider

logger = logging.getLogger(__name__)


class VoiceProviderRegistry:
    """Registro centralizado de proveedores de voz."""

    def __init__(self) -> None:
        self._providers: Dict[str, BaseVoiceProvider] = {}

    def register(self, name: str, provider: BaseVoiceProvider) -> None:
        self._providers[name] = provider
        logger.debug(f"VoiceProviderRegistry: registrado '{name}'")

    def get(self, name: str) -> Optional[BaseVoiceProvider]:
        return self._providers.get(name)

    def available_providers(self) -> list[str]:
        return list(self._providers.keys())

    async def initialize_all(self) -> None:
        for name, provider in self._providers.items():
            try:
                await provider.initialize()
                logger.info(f"Proveedor '{name}' inicializado.")
            except Exception as e:
                logger.error(f"Error inicializando '{name}': {e}")

    async def shutdown_all(self) -> None:
        for name, provider in self._providers.items():
            try:
                await provider.shutdown()
            except Exception as e:
                logger.warning(f"Error cerrando '{name}': {e}")


provider_registry = VoiceProviderRegistry()
