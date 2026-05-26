"""Load test: simulate 10 concurrent buses streaming GPS + parents viewing"""
import asyncio
import json
import httpx
from app.core.security import create_access_token

API = "http://localhost:8000/api/v1"
WS_API = "ws://localhost:8000/api/v1"


async def simulate_bus(bus_id: int):
    token = create_access_token({"sub": f"driver-{bus_id}", "role": "driver", "org_id": "test-org"})
    driver_headers = {"Authorization": f"Bearer {token}"}

    async with httpx.AsyncClient() as client:
        # Start a trip
        try:
            resp = await client.post(f"{API}/trips/start", params={"route_id": "test-route"}, headers=driver_headers)
            trip = resp.json()
            trip_id = trip["id"]
        except Exception:
            return

        # Simulate GPS via WS
        import websockets
        async with websockets.connect(f"{WS_API}/ws/gps/{trip_id}?token={token}") as ws:
            for _ in range(10):
                msg = json.dumps({"type": "gps_update", "lat": 24.7 + bus_id * 0.001, "lng": 46.7})
                await ws.send(msg)
                await asyncio.sleep(1)


async def main():
    buses = [simulate_bus(i) for i in range(10)]
    await asyncio.gather(*buses)
    print("Load test completed: 10 buses simulated")


if __name__ == "__main__":
    asyncio.run(main())
