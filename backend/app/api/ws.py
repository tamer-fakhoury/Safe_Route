from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from app.core.security import decode_token
from app.core.logging import logger
from app.domains.geofence import process_gps_update
import json

router = APIRouter(tags=["ws"])

active_connections: dict[str, list[WebSocket]] = {}


async def verify_ws_token(websocket: WebSocket) -> dict | None:
    token = websocket.query_params.get("token")
    if not token:
        return None
    try:
        return decode_token(token)
    except Exception:
        return None


@router.websocket("/ws/gps/{trip_id}")
async def gps_websocket(websocket: WebSocket, trip_id: str):
    user = await verify_ws_token(websocket)
    if not user:
        await websocket.close(code=4001)
        return

    await websocket.accept()
    if trip_id not in active_connections:
        active_connections[trip_id] = []
    active_connections[trip_id].append(websocket)

    await logger.info("ws_connected", trip_id=trip_id, user=user.get("sub"))

    try:
        while True:
            data = await websocket.receive_text()
            msg = json.loads(data)
            msg["type"] = "gps_update"
            msg["trip_id"] = trip_id
            msg["user_id"] = user.get("sub")

            # Trigger geofence processing
            if "lat" in msg and "lng" in msg:
                try:
                    await process_gps_update(trip_id, msg["lat"], msg["lng"])
                except Exception as e:
                    await logger.error("geofence_process_error", error=str(e))

            # broadcast to all listeners of this trip
            for conn in active_connections.get(trip_id, []):
                try:
                    await conn.send_text(json.dumps(msg))
                except Exception:
                    pass
    except WebSocketDisconnect:
        pass
    finally:
        if trip_id in active_connections:
            active_connections[trip_id] = [c for c in active_connections[trip_id] if c != websocket]
        await logger.info("ws_disconnected", trip_id=trip_id)


@router.get("/ws/connections/{trip_id}")
async def ws_connections_count(trip_id: str):
    return {"trip_id": trip_id, "connections": len(active_connections.get(trip_id, []))}
