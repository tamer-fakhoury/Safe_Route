import httpx
from app.core.config import get_settings
from app.core.logging import logger
from app.services.database import get_pool

settings = get_settings()


async def get_optimized_route(stops: list[dict]) -> list[dict]:
    """Use OSRM to reorder stops for optimal route."""
    if len(stops) < 2:
        return stops

    coords = ";".join(f"{s['lng']},{s['lat']}" for s in stops)
    url = f"{settings.osrm_base_url}/route/v1/driving/{coords}?overview=false&steps=false"

    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(url, timeout=10)
            data = resp.json()
            if data.get("code") != "Ok":
                await logger.warning("osrm_route_failed", code=data.get("code"))
                return stops

            waypoints = data.get("waypoints", [])
            reordered = []
            for wp in waypoints:
                idx = wp.get("waypoint_index", 0)
                if idx < len(stops):
                    reordered.append(stops[idx])
            return reordered if reordered else stops

        except Exception as e:
            await logger.error("osrm_request_failed", error=str(e))
            return stops


async def recalculate_route(trip_id: str):
    """Recalculate route stops after absence, return new ordered stops."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        stops = await conn.fetch(
            """SELECT rs.id, rs.student_id, rs.sequence,
                      ST_Y(rs.location::geometry) as lat, ST_X(rs.location::geometry) as lng,
                      s.full_name
               FROM route_stops rs
               JOIN students s ON s.id = rs.student_id
               WHERE rs.route_id = (SELECT route_id FROM trips WHERE id = $1)
               AND rs.student_id NOT IN (
                   SELECT student_id FROM absences WHERE trip_id = $1
               )
               ORDER BY rs.sequence""",
            trip_id,
        )

    stops_list = [dict(s) for s in stops]
    if len(stops_list) <= 1:
        return stops_list

    optimized = await get_optimized_route(stops_list)

    async with pool.acquire() as conn:
        for i, stop in enumerate(optimized):
            await conn.execute(
                "UPDATE route_stops SET sequence = $1, estimated_minutes_from_start = $2 WHERE id = $3",
                i + 1,
                i * 3,
                stop["id"],
            )

    await logger.info("route_recalculated", trip_id=trip_id, stops=len(optimized))
    return optimized
