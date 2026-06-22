"""
Unit Tests — Voice Service Providers
Framework: pytest + pytest-asyncio
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestBaseVoiceProvider:
    """Tests para el contrato base de proveedores."""

    def test_base_provider_is_abstract(self):
        from providers.base_provider import BaseVoiceProvider
        with pytest.raises(TypeError):
            BaseVoiceProvider()  # No se puede instanciar directamente

    def test_clone_voice_raises_not_implemented_by_default(self):
        """clone_voice debe lanzar NotImplementedError en la base."""
        import asyncio
        from providers.base_provider import BaseVoiceProvider

        class ConcreteProvider(BaseVoiceProvider):
            async def initialize(self): pass
            async def synthesize(self, text, voice_id, language, settings): return "/fake/path.mp3"
            async def is_connected(self): return True

        p = ConcreteProvider()
        with pytest.raises(NotImplementedError):
            asyncio.run(p.clone_voice("/sample.mp3", "TestVoice", {}))


class TestVoiceProviderRegistry:
    """Tests para el registry de proveedores."""

    def test_register_and_get(self):
        from services.provider_registry import VoiceProviderRegistry
        from providers.base_provider import BaseVoiceProvider

        class FakeProvider(BaseVoiceProvider):
            async def initialize(self): pass
            async def synthesize(self, *a, **kw): return "/fake.mp3"
            async def is_connected(self): return True

        registry = VoiceProviderRegistry()
        fp = FakeProvider()
        registry.register("fake", fp)
        assert registry.get("fake") is fp

    def test_get_nonexistent_returns_none(self):
        from services.provider_registry import VoiceProviderRegistry
        registry = VoiceProviderRegistry()
        assert registry.get("nonexistent") is None

    def test_available_providers_returns_names(self):
        from services.provider_registry import VoiceProviderRegistry
        from providers.base_provider import BaseVoiceProvider

        class FakeProvider(BaseVoiceProvider):
            async def initialize(self): pass
            async def synthesize(self, *a, **kw): return "/fake.mp3"
            async def is_connected(self): return True

        registry = VoiceProviderRegistry()
        registry.register("a", FakeProvider())
        registry.register("b", FakeProvider())
        assert set(registry.available_providers()) == {"a", "b"}


@pytest.mark.asyncio
class TestBarkProviderUnavailable:
    """Tests para BarkProvider cuando Bark no está instalado."""

    async def test_bark_provider_not_available_without_bark(self):
        """Si Bark no está instalado, is_connected devuelve False."""
        with patch.dict("sys.modules", {"bark": None}):
            from providers.bark_provider import BarkProvider
            p = BarkProvider()
            await p.initialize()
            assert await p.is_connected() is False

    async def test_bark_synthesize_raises_when_unavailable(self):
        from providers.bark_provider import BarkProvider
        p = BarkProvider()
        # Sin initialize, _available = False
        with pytest.raises(RuntimeError, match="no está disponible"):
            await p.synthesize("hola mundo", None, "es", {})
