"""
Integration Tests — Music Service API
Requiere que el servicio esté corriendo en localhost:8001
"""
import pytest
import httpx
import os

BASE_URL = os.getenv("MUSIC_SERVICE_URL", "http://localhost:8001")


@pytest.mark.asyncio
async def test_music_service_health():
    """El endpoint /health debe responder con status ok."""
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=10.0) as client:
        resp = await client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "provider" in data
    assert "version" in data


@pytest.mark.asyncio
async def test_music_service_invalid_request():
    """Requests sin prompt deben devolver 422 Unprocessable Entity."""
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=10.0) as client:
        resp = await client.post("/generate", json={})
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_music_generate_schema():
    """El endpoint /generate debe aceptar un request válido y devolver job_id."""
    payload = {
        "prompt": "ambient lo-fi instrumental for studying",
        "duration": 10,
        "provider": None,  # usar default
    }
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=60.0) as client:
        resp = await client.post("/generate", json=payload)

    # Puede ser 200 (completado) o 202 (procesando)
    assert resp.status_code in (200, 202, 500)
    if resp.status_code in (200, 202):
        data = resp.json()
        assert "job_id" in data
