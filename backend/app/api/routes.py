from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.core.security import get_current_user
from app.services.database import get_pool

router = APIRouter(tags=["routes"])


class RouteCreate(BaseModel):
    name: str
    bus_id: str


class RouteStopCreate(BaseModel):
    student_id: str
    sequence: int
    lat: float
    lng: float


@router.get("/routes")
async def list_routes(current_user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT r.id, r.name, r.status, b.plate_number,
                      (SELECT COUNT(*) FROM route_stops WHERE route_id = r.id) as stop_count
               FROM routes r
               LEFT JOIN buses b ON b.id = r.bus_id
               WHERE r.org_id = $1""",
            current_user["org_id"],
        )
    return [dict(r) for r in rows]


@router.post("/routes", status_code=201)
async def create_route(req: RouteCreate, current_user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        route = await conn.fetchrow(
            """INSERT INTO routes (org_id, name, bus_id)
               VALUES ($1,$2,$3)
               RETURNING id, name, status""",
            current_user["org_id"], req.name, req.bus_id,
        )
    return dict(route)


@router.get("/routes/{route_id}/stops")
async def list_route_stops(route_id: str, current_user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT rs.id, rs.sequence, rs.estimated_minutes_from_start,
                      s.full_name, s.rfid_tag,
                      ST_X(rs.location::geometry) as lng, ST_Y(rs.location::geometry) as lat
               FROM route_stops rs
               JOIN students s ON s.id = rs.student_id
               WHERE rs.route_id = $1
               ORDER BY rs.sequence""",
            route_id,
        )
    return [dict(r) for r in rows]


@router.post("/routes/{route_id}/stops", status_code=201)
async def add_route_stop(route_id: str, req: RouteStopCreate, current_user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        stop = await conn.fetchrow(
            """INSERT INTO route_stops (route_id, student_id, sequence, location)
               VALUES ($1,$2,$3,ST_SetSRID(ST_MakePoint($4,$5),4326)::geography)
               RETURNING id, sequence""",
            route_id, req.student_id, req.sequence, req.lng, req.lat,
        )
    return dict(stop)
