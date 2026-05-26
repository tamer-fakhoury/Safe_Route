# Safe-Route PROJECT MAP

## TECH_STACK
- Backend: Python 3.13+, FastAPI, SQLAlchemy 2.x, asyncpg, PostgreSQL 18 + PostGIS
- Cache/Queue: Redis 8.6
- Mobile: React Native (Expo SDK 53), RN 0.85.3
- Web: Next.js 16.2, React 19, TailwindCSS
- Maps: OSM tiles + OSRM self-hosted
- Auth: JWT (HS256), python-jose, passlib[bcrypt]
- Notifications: Firebase Cloud Messaging (FCM)
- Logging: structlog (async JSON)
- Container: Docker, docker-compose
- Testing: pytest + httpx + pytest-asyncio

## SYSTEM_FLOW
1. GPS Stream -> WebSocket (/ws/gps/{trip_id}) -> Redis Pub/Sub -> Geofence Service
2. Geofence Service <- consume GPS -> haversine 500m proximity check -> FCM push -> geofence_events table
3. RFID Scan -> POST /api/v1/trips/{id}/check-in -> Attendance Service -> FCM parent notification
4. Absence -> POST /api/v1/students/{id}/absent -> recalculate_route() -> OSRM HTTP -> reorder stops

## ARCHITECTURE
Monolithic modular (FastAPI) - 1 deployable backend service.
Not microservices - 5-20 schools range does not need it.
Horizontal scaling: multiple FastAPI workers + Redis for shared state.
PostGIS geospatial queries for geofencing and proximity.

## ORPHANS & PENDING
[ ] OSRM Saudi Arabia map data download + extraction (run ops/osrm/setup.sh)
[ ] Firebase project setup + FCM key configuration
[ ] Domain name + SSL (Let's Encrypt) for production
[ ] CI/CD pipeline (GitHub Actions)
[ ] Production PostgreSQL tuning (max_connections, shared_buffers)
