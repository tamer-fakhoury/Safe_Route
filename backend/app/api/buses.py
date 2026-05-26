from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from app.core.security import get_current_user
from app.services.database import get_pool

router = APIRouter(tags=["buses"])


class BusCreate(BaseModel):
    plate_number: str
    capacity: int = 30
    driver_id: str | None = None
    supervisor_id: str | None = None


@router.get("/buses")
async def list_buses(current_user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT b.id, b.plate_number, b.capacity, b.is_active,
                      d.full_name as driver_name, s.full_name as supervisor_name
               FROM buses b
               LEFT JOIN users d ON d.id = b.driver_id
               LEFT JOIN users s ON s.id = b.supervisor_id
               WHERE b.org_id = $1""",
            current_user["org_id"],
        )
    return [dict(r) for r in rows]


@router.post("/buses", status_code=201)
async def create_bus(req: BusCreate, current_user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        bus = await conn.fetchrow(
            """INSERT INTO buses (org_id, plate_number, capacity, driver_id, supervisor_id)
               VALUES ($1,$2,$3,$4,$5)
               RETURNING id, plate_number, capacity, is_active""",
            current_user["org_id"], req.plate_number, req.capacity, req.driver_id, req.supervisor_id,
        )
    return dict(bus)
