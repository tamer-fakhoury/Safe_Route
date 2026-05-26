# Safe-Route Deployment Guide

## Prerequisites
- Docker & Docker Compose v2+
- 4GB+ RAM, 2+ CPUs
- OSM map data for target region (~500MB for Saudi Arabia)

## Quick Start

### 1. Environment Setup
```bash
cp backend/.env.example backend/.env
# Edit .env with your SECRET_KEY (use: openssl rand -base64 32)
```

### 2. Database & Cache
```bash
docker compose -f ops/docker-compose.yml up -d db redis
```

### 3. OSRM Routing Engine
```bash
bash ops/osrm/setup.sh
docker compose -f ops/docker-compose.yml up -d osrm
```

### 4. API Server
```bash
docker compose -f ops/docker-compose.yml up -d api
```

### 5. Web Dashboard
```bash
cd web && npm install && npm run build && npm start
```

### 6. Mobile Apps
```bash
cd mobile && npm install && npx expo start
```

## Production Checklist
- [ ] Generate strong SECRET_KEY
- [ ] Configure FCM server key for push notifications
- [ ] Set CORS_ORIGINS to dashboard domain
- [ ] Enable PostgreSQL SSL connections
- [ ] Set up reverse proxy (see ops/nginx/)
- [ ] Configure log aggregation (ELK / Datadog)
- [ ] Run load test: python scripts/load_test.py

## Architecture Overview
```
User ←→ Nginx ←→ FastAPI (4 workers) ←→ PostgreSQL + PostGIS
                  ↕ WebSocket
                  Redis (pub/sub, cache)
                  ↕ HTTP
                  OSRM (route optimization)
```

## Environment Variables
| Variable | Required | Default | Description |
|---|---|---|---|
| DATABASE_URL | Yes | — | PostgreSQL async connection |
| REDIS_URL | Yes | redis://redis:6379/0 | Redis connection |
| SECRET_KEY | Yes | — | JWT signing key (32+ bytes) |
| FCM_SERVER_KEY | No | — | Firebase Cloud Messaging |
| GEOFENCE_RADIUS_METERS | No | 500 | Proximity alert radius |
| OSRM_BASE_URL | No | http://osrm:5000 | OSRM service URL |

## Scaling
- Add more FastAPI workers behind Nginx
- For 20+ schools, split DB read replicas
- For 500+ concurrent buses, scale WebSocket horizontally with Redis pub/sub
