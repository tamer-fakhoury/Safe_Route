import math
from app.core.logging import logger
from app.core.config import get_settings

settings = get_settings()

GEOFENCE_RADIUS = settings.geofence_radius_meters  # 500m


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def is_within_geofence(bus_lat: float, bus_lon: float, stop_lat: float, stop_lon: float) -> tuple[bool, float]:
    dist = haversine_distance(bus_lat, bus_lon, stop_lat, stop_lon)
    return dist <= GEOFENCE_RADIUS, round(dist, 1)


async def process_gps_update(trip_id: str, bus_lat: float, bus_lon: float):
    from app.services.database import get_pool

    pool = await get_pool()
    async with pool.acquire() as conn:
        stops = await conn.fetch(
            """SELECT rs.id, rs.student_id, s.parent_id, u.fcm_token,
                      ST_Y(rs.location::geometry) as lat, ST_X(rs.location::geometry) as lon
               FROM route_stops rs
               JOIN students s ON s.id = rs.student_id
               LEFT JOIN users u ON u.id = s.parent_id
               WHERE rs.route_id = (SELECT route_id FROM trips WHERE id = $1)
               AND rs.student_id NOT IN (
                   SELECT student_id FROM attendance_logs WHERE trip_id = $1 AND action = 'check_in'
               )""",
            trip_id,
        )

        for stop in stops:
            within, dist = is_within_geofence(bus_lat, bus_lon, stop["lat"], stop["lon"])
            if within:
                await conn.execute(
                    """INSERT INTO geofence_events (trip_id, student_id, parent_id, distance_meters)
                       VALUES ($1,$2,$3,$4) ON CONFLICT DO NOTHING""",
                    trip_id, stop["student_id"], stop["parent_id"], dist,
                )

                if stop["fcm_token"]:
                    await send_fcm_notification(
                        stop["fcm_token"],
                        title="تنبيه قدوم الباص",
                        body=f"باص الطالب على بعد {int(dist)} متر، يرجى التهيئة للخروج",
                    )

                await logger.info("geofence_triggered",
                    trip_id=trip_id, student_id=str(stop["student_id"]), distance=dist)


async def send_fcm_notification(token: str, title: str, body: str):
    try:
        import firebase_admin
        from firebase_admin import credentials, messaging

        if not firebase_admin._apps:
            cred = credentials.ApplicationDefault()
            firebase_admin.initialize_app(cred)

        msg = messaging.Message(
            notification=messaging.Notification(title=title, body=body),
            token=token,
        )
        response = messaging.send(msg)
        await logger.info("fcm_sent", response=response)
    except Exception as e:
        await logger.error("fcm_failed", error=str(e))
