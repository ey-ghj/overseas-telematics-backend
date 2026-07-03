"""
Tests for the aggregated dashboard endpoint consumed by the Vue frontend:
GET /api/v1/dashboard/{scope}
"""
import pytest
from httpx import AsyncClient

SCOPES = ["global", "uk", "europe"]

# Keys the frontend `DashboardData` type requires to render without crashing.
REQUIRED_KEYS = {
    "scope", "kpi", "marketRanking", "onlineTrend", "activationTrend",
    "dauTrend", "taskHealth", "issueClosure", "issueType", "alerts", "mapData",
}

KPI_KEYS = {
    "totalActivation", "currentOnline", "newActivationToday", "peakOnline",
    "ojDau", "ebroDau", "remoteControlSuccessRate", "taskSuccessRate", "openIssues",
}


@pytest.mark.parametrize("scope", SCOPES)
async def test_aggregate_returns_full_structure(client: AsyncClient, scope: str):
    """Each scope returns a complete, camelCase DashboardData payload."""
    response = await client.get(f"/api/v1/dashboard/{scope}")
    assert response.status_code == 200

    body = response.json()
    assert body["code"] == 0
    data = body["data"]

    # All blocks present so the frontend never renders empty.
    assert REQUIRED_KEYS.issubset(data.keys())
    assert data["scope"] == scope

    # KPI shape (camelCase) matches the frontend contract.
    assert KPI_KEYS.issubset(data["kpi"].keys())

    # Collections are non-empty lists (stable fallback guarantees content).
    for key in ("marketRanking", "onlineTrend", "dauTrend", "taskHealth", "alerts", "mapData"):
        assert isinstance(data[key], list)
        assert len(data[key]) > 0

    # No real data in the in-memory test DB -> explainable fallback status.
    assert body["meta"]["data_status"] in ("fallback", "real")


async def test_uk_map_data_has_coordinates(client: AsyncClient):
    """Map data items expose the coordinates the geo panel needs."""
    response = await client.get("/api/v1/dashboard/uk")
    data = response.json()["data"]
    first = data["mapData"][0]
    assert "coordinates" in first
    assert isinstance(first["coordinates"], list)
    assert len(first["coordinates"]) == 2


async def test_invalid_scope_does_not_crash(client: AsyncClient):
    """Unknown scope returns a clean error envelope, not a 500."""
    response = await client.get("/api/v1/dashboard/atlantis")
    assert response.status_code == 200
    body = response.json()
    assert body["meta"]["data_status"] == "error"
