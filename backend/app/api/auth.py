from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from app.core.config import get_settings
from app.core.security import hash_password, verify_password, create_access_token, get_current_user
from app.core.logging import logger
from app.services.database import get_pool

router = APIRouter(tags=["auth"])
settings = get_settings()


class RegisterRequest(BaseModel):
    full_name: str
    phone: str
    email: str | None = None
    password: str
    role: str = "parent"
    org_id: str | None = None


class LoginRequest(BaseModel):
    phone: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


@router.post("/auth/register", status_code=201)
async def register(req: RegisterRequest):
    pool = await get_pool()
    async with pool.acquire() as conn:
        existing = await conn.fetchrow("SELECT id FROM users WHERE phone = $1", req.phone)
        if existing:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Phone already registered")

        if not req.org_id:
            org = await conn.fetchrow("SELECT id FROM organizations LIMIT 1")
            if not org:
                raise HTTPException(status_code=400, detail="No organization exists")
            req.org_id = str(org["id"])

        hashed = hash_password(req.password)
        user = await conn.fetchrow(
            """INSERT INTO users (org_id, full_name, phone, email, password_hash, role)
               VALUES ($1,$2,$3,$4,$5,$6)
               RETURNING id, org_id, full_name, phone, role, locale""",
            req.org_id, req.full_name, req.phone, req.email, hashed, req.role,
        )
    await logger.info("user_registered", phone=req.phone, role=req.role)
    token = create_access_token({"sub": str(user["id"]), "role": user["role"], "org_id": str(user["org_id"])})
    return TokenResponse(access_token=token, user=dict(user))


@router.post("/auth/login")
async def login(req: LoginRequest):
    pool = await get_pool()
    async with pool.acquire() as conn:
        user = await conn.fetchrow(
            "SELECT id, org_id, full_name, phone, role, password_hash, locale FROM users WHERE phone = $1 AND is_active = TRUE",
            req.phone,
        )
    if not user or not verify_password(req.password, user["password_hash"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    await logger.info("user_login", phone=req.phone)
    token = create_access_token({"sub": str(user["id"]), "role": user["role"], "org_id": str(user["org_id"])})
    return TokenResponse(access_token=token, user={k: str(v) if k in ("id", "org_id") else v for k, v in dict(user).items() if k != "password_hash"})


@router.get("/auth/me")
async def me(current_user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        user = await conn.fetchrow(
            "SELECT id, org_id, full_name, phone, email, role, locale FROM users WHERE id = $1",
            current_user["sub"],
        )
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return dict(user)
