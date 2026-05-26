# Safe-Route — منصة أتمتة وتتبع النقل المدرسي الذكي

**Safe-Route** is a SaaS platform for smart school transportation tracking and automation. It provides real-time GPS tracking with geofencing, RFID-based attendance, dynamic route optimization, and multi-platform apps for parents, drivers, and supervisors.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.13+, FastAPI, asyncpg, structlog |
| Database | PostgreSQL 18 + PostGIS |
| Cache / Pub-Sub | Redis 8.6 |
| Web Dashboard | Next.js 16.2, React 19, TailwindCSS |
| Mobile | React Native 0.85.3 (Expo SDK 53) |
| Routing Engine | OSRM (self-hosted) |
| Push Notifications | Firebase Cloud Messaging (FCM) |
| Auth | JWT (HS256), passlib[bcrypt] |
| Containerization | Docker, docker-compose |

## Architecture

```
┌─────────────┐   ┌──────────────┐   ┌──────────────┐
│ Parent App  │   │ Driver App   │   │ Supervisor   │
│ (Expo RN)   │   │ (Expo RN)    │   │ (Expo RN)    │
└──────┬──────┘   └──────┬───────┘   └──────┬───────┘
       │                 │                   │
       └─────────────────┼───────────────────┘
                         │ HTTP + WebSocket
               ┌─────────▼─────────┐
               │  FastAPI Backend  │
               │  + Geofence Svc   │
               │  + Route Opt Svc  │
               └─────────┬─────────┘
          ┌──────────────┼──────────────┐
          ▼              ▼              ▼
    PostgreSQL      Redis 8.6        OSRM
    + PostGIS       (pub/sub)    (routing)
```

## System Flow

1. **GPS Tracking** — Driver app streams GPS via WebSocket (`/ws/gps/{trip_id}`) → Geofence Service checks 500m proximity → FCM push to parent
2. **RFID Check-in/Out** — Supervisor scans student RFID → API creates attendance_log → FCM notification to parent ("صعد أحمد الباص")
3. **Absence / Route Optimization** — Parent marks absence → API removes stop → OSRM recalculates optimal route → Driver sees updated route

## Quick Start

### Prerequisites
- Docker & Docker Compose v2+
- Python 3.11+ (for local development)
- Node.js 22+ (for web dashboard)

### 1. Environment Setup
```bash
cp backend/.env.example backend/.env
# Edit SECRET_KEY: openssl rand -base64 32
```

### 2. Database & Cache
```bash
docker compose -f ops/docker-compose.yml up -d db redis
```

### 3. OSRM Routing Engine (optional for route optimization)
```bash
bash ops/osrm/setup.sh
docker compose -f ops/docker-compose.yml up -d osrm
```

### 4. API Server
```bash
docker compose -f ops/docker-compose.yml up -d api
```

The API will be available at `http://localhost:8000`. Health check: `GET /health`

### 5. Web Dashboard
```bash
cd web
npm install
npm run build
npm start
# Opens at http://localhost:3000
```

### 6. Mobile Apps
```bash
cd mobile
npm install
npx expo start
# Scan QR code with Expo Go app
```

## API Endpoints

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| POST | `/api/v1/auth/register` | Register new user | No |
| POST | `/api/v1/auth/login` | Login (phone + password) | No |
| GET | `/api/v1/auth/me` | Current user info | JWT |
| GET | `/api/v1/students` | List students (org-scoped) | JWT |
| POST | `/api/v1/students` | Create student | JWT |
| PATCH | `/api/v1/students/{id}/absent` | Mark student absent | JWT |
| GET | `/api/v1/buses` | List buses | JWT |
| POST | `/api/v1/buses` | Create bus | JWT |
| GET | `/api/v1/routes` | List routes | JWT |
| POST | `/api/v1/routes` | Create route | JWT |
| GET | `/api/v1/routes/{id}/stops` | List route stops | JWT |
| POST | `/api/v1/routes/{id}/stops` | Add stop to route | JWT |
| GET | `/api/v1/trips` | List trips | JWT |
| POST | `/api/v1/trips/start` | Start a new trip | JWT |
| POST | `/api/v1/trips/{id}/check-in` | RFID check-in | JWT |
| POST | `/api/v1/trips/{id}/check-out` | Check-out | JWT |
| WS | `/api/v1/ws/gps/{trip_id}` | Real-time GPS stream | JWT (query) |

## Testing

```bash
cd backend
python -m pytest tests/ -v
```

## Deployment

See full deployment guide at [`ops/DEPLOY.md`](ops/DEPLOY.md).

### Production Checklist
- [ ] Generate strong `SECRET_KEY`
- [ ] Configure `FCM_SERVER_KEY` for push notifications
- [ ] Set `CORS_ORIGINS` to dashboard domain
- [ ] Enable PostgreSQL SSL
- [ ] Set up reverse proxy (see `ops/nginx/`)
- [ ] Run `python scripts/load_test.py`

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `DATABASE_URL` | Yes | — | PostgreSQL async connection string |
| `REDIS_URL` | Yes | `redis://redis:6379/0` | Redis connection |
| `SECRET_KEY` | Yes | — | JWT signing key (32+ bytes) |
| `FCM_SERVER_KEY` | No | — | Firebase Cloud Messaging server key |
| `GEOFENCE_RADIUS_METERS` | No | `500` | Proximity alert radius |
| `OSRM_BASE_URL` | No | `http://osrm:5000` | OSRM service URL |

## License

MIT
