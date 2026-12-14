"""Optional, one-time rebuild of road/walking demo shapes (not needed to run app).

Uses OSRM/FOSSGIS, <=1 request/second. Returns cached GeoJSON-like coordinate arrays.
These are road-routing results, not an official jeep service or franchise dataset.
Run: python build_route_shapes.py
"""
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from data import CONNECTIONS, PLACES
from route_map import route_key, valid_path


def build():
    target = Path(__file__).with_name("route_shapes.json")
    existing = json.loads(target.read_text()) if target.exists() else {"routes": {}}
    routes = existing.get("routes", {})
    last_request = 0
    failures = []
    for connection in CONNECTIONS:
        if connection["mode"] == "train":
            continue
        for a, b in ((connection["a"], connection["b"]), (connection["b"], connection["a"])):
            leg = {**connection, "a": a, "b": b}
            key = route_key(leg)
            if valid_path(routes.get(key, {}).get("coordinates")):
                print(key, "using cached geometry", flush=True)
                continue
            points = ";".join(f"{PLACES[s]['lon']},{PLACES[s]['lat']}" for s in (a, b))
            profile = "routed-foot" if connection["mode"] == "walk" else "routed-car"
            url = f"https://routing.openstreetmap.de/{profile}/route/v1/driving/{points}?overview=full&geometries=geojson&steps=false"
            time.sleep(max(0, 1.05 - (time.monotonic() - last_request)))
            last_request = time.monotonic()
            try:
                request = urllib.request.Request(url, headers={"User-Agent": "SakayEducationalPrototype/1.0"})
                with urllib.request.urlopen(request, timeout=10) as response:
                    result = json.load(response)
                geometry = result["routes"][0]["geometry"]["coordinates"]
                if result.get("code") != "Ok" or not valid_path(geometry):
                    raise ValueError("No usable geometry returned")
                routes[key] = {"coordinates": geometry, "source": "OSRM / FOSSGIS / OpenStreetMap", "mode": connection["mode"], "retrieved_at": datetime.now(timezone.utc).isoformat(), "verified_jeep_route": False}
                print(key, len(geometry), "points", flush=True)
            except (OSError, ValueError, KeyError, IndexError) as error:
                failures.append(key)
                print(key, "unavailable:", error, flush=True)
    payload = {"notice": "Road-based demo paths, not verified jeep franchise routes. Rail connections are illustrative.", "attribution": "© OpenStreetMap contributors; routing by OSRM / FOSSGIS", "routes": routes}
    target.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    print("Saved", len(routes), "shapes;", len(failures), "requests unavailable")


if __name__ == "__main__":
    build()
