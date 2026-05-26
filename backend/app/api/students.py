from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from app.core.security import get_current_user
from app.core.logging import logger
from app.services.database import get_pool
from app.domains.routing import recalculate_route

router = APIRouter(tags=["students"])


class StudentCreate(BaseModel):
    full_name: str
    grade: str | None = None
    rfid_tag: str | None = None
    parent_phone: str | None = None
    home_lat: float | None = None
    home_lng: float | None = None


class StudentResponse(BaseModel):
    id: str
    full_name: str
    grade: str | None
    rfid_tag: str | None
    is_active: bool


@router.get("/students")
async def list_students(current_user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT id, full_name, grade, rfid_tag, is_active FROM students WHERE org_id = $1 ORDER BY full_name",
            current_user["org_id"],
        )
    return [dict(r) for r in rows]


@router.post("/students", status_code=201)
async def create_student(req: StudentCreate, current_user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        parent = None
        if req.parent_phone:
            parent = await conn.fetchrow("SELECT id FROM users WHERE phone = $1 AND role = 'parent'", req.parent_phone)

        location = None
        if req.home_lat is not None and req.home_lng is not None:
            location = f"SRID=4326;POINT({req.home_lng} {req.home_lat})"

        student = await conn.fetchrow(
            """INSERT INTO students (org_id, parent_id, full_name, grade, rfid_tag, home_location)
               VALUES ($1,$2,$3,$4,$5,
                   CASE WHEN $6::text IS NOT NULL THEN $6::geography ELSE NULL END)
               RETURNING id, full_name, grade, rfid_tag, is_active""",
            current_user["org_id"],
            parent["id"] if parent else None,
            req.full_name,
            req.grade,
            req.rfid_tag,
            location,
        )
    await logger.info("student_created", name=req.full_name, org=current_user["org_id"])
    return dict(student)


@router.patch("/students/{student_id}/absent")
async def mark_absent(student_id: str, current_user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        trip = await conn.fetchrow(
            """SELECT id FROM trips
               WHERE route_id IN (SELECT id FROM routes WHERE org_id = $1)
               AND trip_date = CURRENT_DATE AND status = 'scheduled'""",
            current_user["org_id"],
        )
        if not trip:
            raise HTTPException(status_code=400, detail="No active trip today")

        await conn.execute(
            """INSERT INTO absences (student_id, trip_id, date, reported_by)
               VALUES ($1,$2,CURRENT_DATE,$3)
               ON CONFLICT (student_id, date) DO NOTHING""",
            student_id, trip["id"], current_user["sub"],
        )
        await recalculate_route(str(trip["id"]))
    await logger.info("absence_marked", student_id=student_id)
    return {"status": "absent_marked", "route_recalculated": True}
