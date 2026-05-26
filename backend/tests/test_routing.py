import pytest
from app.domains.routing import get_optimized_route


@pytest.mark.asyncio
async def test_get_optimized_route_returns_same_if_single():
    stops = [{"id": "1", "lat": 24.7, "lng": 46.7, "full_name": "Test"}]
    result = await get_optimized_route(stops)
    assert len(result) == 1
    assert result[0]["id"] == "1"


@pytest.mark.asyncio
async def test_get_optimized_route_handles_empty():
    assert await get_optimized_route([]) == []


@pytest.mark.asyncio
async def test_get_optimized_route_fallback_on_no_osrm():
    stops = [
        {"id": "1", "lat": 24.7, "lng": 46.7, "full_name": "A"},
        {"id": "2", "lat": 24.8, "lng": 46.8, "full_name": "B"},
    ]
    result = await get_optimized_route(stops)
    # Should fallback to original order if OSRM unavailable
    assert len(result) == 2
    assert result[0]["id"] == "1"
