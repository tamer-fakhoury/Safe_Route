from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from app.core.security import get_current_user
from app.core.logging import logger
from app.services.database import get_pool

router = APIRouter(tags=["trips"])


class CheckInRequest(BaseModel):
    student_id: str
    method: str = "rfid"
    lat: float | None = None
    lng: float | None = None


@router.get("/trips")
async def list_trips(current_user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT t.id, t.trip_date, t.status, t.started_at, t.ended_at,
                      r.name as route_name, b.plate_number
               FROM trips t
               JOIN routes r ON r.id = t.route_id
               LEFT JOIN buses b ON b.id = r.bus_id
               WHERE r.org_id = $1
               ORDER BY t.trip_date DESC, t.created_at DESC
               LIMIT 50""",
            current_user["org_id"],
        )
    return [dict(r) for r in rows]


@router.post("/trips/start", status_code=201)
async def start_trip(route_id: str, current_user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        trip = await conn.fetchrow(
            """INSERT INTO trips (route_id, trip_date, status, started_at)
               VALUES ($1, CURRENT_DATE, 'in_progress', NOW())
               RETURNING id, route_id, trip_date, status, started_at""",
            route_id,
        )
    await logger.info("trip_started", trip_id=str(trip["id"]), route_id=route_id)
    return dict(trip)


@router.post("/trips/{trip_id}/check-in")
async def check_in(trip_id: str, req: CheckInRequest, current_user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        location = None
        if req.lat is not None and req.lng is not None:
            location = f"SRID=4326;POINT({req.lng} {req.lat})"

        log = await conn.fetchrow(
            """INSERT INTO attendance_logs (trip_id, student_id, action, location, scanned_by, method)
               VALUES ($1,$2,'check_in',
                   CASE WHEN $3::text IS NOT NULL THEN $3::geography ELSE NULL END,
                   $4, $5)
               RETURNING id, student_id, timestamp""",
            trip_id, req.student_id, location, current_user["sub"], req.method,
        )
    await logger.info("check_in", trip_id=trip_id, student_id=req.student_id, method=req.method)
    return dict(log)


@router.post("/trips/{trip_id}/check-out")
async def check_out(trip_id: str, req: CheckInRequest, current_user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        location = None
        if req.lat is not None and req.lng is not None:
            location = f"SRID=4326;POINT({req.lng} {req.lat})"

        log = await conn.fetchrow(
            """INSERT INTO attendance_logs (trip_id, student_id, action, location, scanned_by, method)
               VALUES ($1,$2,'check_out',
                   CASE WHEN $3::text IS NOT NULL THEN $3::geography ELSE NULL END,
                   $4, $5)
               RETURNING id, student_id, timestamp""",
            trip_id, req.student_id, location, current_user["sub"], req.method,
        )

        # auto-complete trip if all students checked out
        total = await conn.fetchval(
            "SELECT COUNT(*) FROM route_stops WHERE route_id = (SELECT route_id FROM trips WHERE id = $1)",
            trip_id,
        )
        checked = await conn.fetchval(
            "SELECT COUNT(*) FROM attendance_logs WHERE trip_id = $1 AND action = 'check_out'",
            trip_id,
        )
        if total == checked:
            await conn.execute("UPDATE trips SET status = 'completed', ended_at = NOW() WHERE id = $1", trip_id)

    await logger.info("check_out", trip_id=trip_id, student_id=req.student_id)
    return dict(log)
