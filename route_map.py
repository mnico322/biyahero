"""Build visible map paths with PyDeck. All coordinates are [longitude, latitude].

OSRM car geometry is a roadway demo, not a verified jeep franchise shape.
Verified operator GeoJSON can replace route_shapes.json without changing the UI.
"""
import base64
import json
import math
from pathlib import Path
import pydeck as pdk
from pydeck.types import String
from data import PLACES
from loading_areas import area_markers

COLORS = {"jeep": [8, 151, 101, 255], "train": [122, 76, 194, 255], "walk": [230, 149, 33, 255]}
SHAPES_PATH = Path(__file__).with_name("route_shapes.json")


def route_key(leg):
    return f"{leg['id']}:{leg['a']}:{leg['b']}"


def load_shapes():
    if not SHAPES_PATH.exists():
        return {}
    try:
        return json.loads(SHAPES_PATH.read_text(encoding="utf-8")).get("routes", {})
    except (OSError, ValueError):
        return {}


def coordinate(stop):
    return [PLACES[stop]["lon"], PLACES[stop]["lat"]]


def valid_path(path):
    return isinstance(path, list) and len(path) >= 2 and all(isinstance(p, list) and len(p) >= 2 and all(isinstance(n, (int, float)) and math.isfinite(n) for n in p[:2]) and -180 <= p[0] <= 180 and -90 <= p[1] <= 90 for p in path)


def dashed_segments(path, count=16):
    # Visible gaps mark missing geometry instead of presenting a straight line as a road.
    a, b = path[0], path[-1]
    for i in range(count):
        start, end = i / count, (i + .58) / count
        yield [[a[j] + (b[j] - a[j]) * start for j in (0, 1)], [a[j] + (b[j] - a[j]) * end for j in (0, 1)]]


def map_data(trip, shapes=None):
    shapes = load_shapes() if shapes is None else shapes
    lines, pins, warnings = [], [], []
    for index, leg in enumerate(trip["legs"]):
        stored = shapes.get(route_key(leg), {})
        path = stored.get("coordinates")
        if valid_path(path):
            label = "Road-based demo path" if leg["mode"] == "jeep" else "Walking path from routing service"
            fragments = [path]
        else:
            path = [coordinate(leg["a"]), coordinate(leg["b"])]
            label = "Illustrative rail connection" if leg["mode"] == "train" else "Schematic only — road geometry unavailable"
            fragments = [path] if leg["mode"] == "train" else list(dashed_segments(path))
            if leg["mode"] != "train":
                warnings.append(leg["label"])
        for fragment in fragments:
            lines.append({"path": fragment, "color": COLORS[leg["mode"]], "name": leg["label"], "detail": label})
        if index == 0:
            pins.append({"position": coordinate(leg["a"]), "name": PLACES[leg["a"]]["name"], "detail": "Start here", "color": [8, 127, 91], "number": "1"})
        pins.append({"position": coordinate(leg["b"]), "name": PLACES[leg["b"]]["name"], "detail": "Destination" if index == len(trip["legs"]) - 1 else "Change rides here", "color": [25, 55, 45] if index == len(trip["legs"]) - 1 else [122, 76, 194], "number": str(index + 2)})
    for item in lines + pins:
        item["tooltip_text"] = f"{item['name']}\n{item['detail']}"
    return lines, pins, warnings


# Embedded icon needs no external icon service. Positions below are demo-only.
_JEEP_SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 48 48"><rect x="1" y="1" width="46" height="46" rx="14" fill="#087f5b" stroke="white" stroke-width="2"/><g fill="none" stroke="white" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><rect x="12" y="10" width="24" height="27" rx="5"/><path d="M12 23h24M24 10v13M15 37v3M33 37v3"/><path d="M17 30h1M30 30h1"/></g></svg>'
JEEP_ICON = "data:image/svg+xml;base64," + base64.b64encode(_JEEP_SVG.encode()).decode()

# Functional B/U callouts: the dot anchors the area, while the letter sits
# 33 pixels left so a nearby jeep icon does not hide the tap target.
_AREA_SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="96" height="48" viewBox="0 0 96 48"><g><path d="M25 24H47" stroke="white" stroke-width="5"/><path d="M25 24H47" stroke="#1475b0" stroke-width="2"/><circle cx="14" cy="24" r="12" fill="#1475b0" stroke="white" stroke-width="2"/><text x="14" y="28.5" text-anchor="middle" font-family="Arial,sans-serif" font-size="13" font-weight="bold" fill="white">B</text><circle cx="47" cy="24" r="2" fill="#1475b0"/></g><g transform="translate(48 0)"><path d="M25 24H47" stroke="white" stroke-width="5"/><path d="M25 24H47" stroke="#bf7017" stroke-width="2"/><circle cx="14" cy="24" r="12" fill="#bf7017" stroke="white" stroke-width="2"/><text x="14" y="28.5" text-anchor="middle" font-family="Arial,sans-serif" font-size="13" font-weight="bold" fill="white">U</text><circle cx="47" cy="24" r="2" fill="#bf7017"/></g></svg>'
AREA_ICON = "data:image/svg+xml;base64," + base64.b64encode(_AREA_SVG.encode()).decode()



def point_along(path, fraction):
    """Place an illustrative icon on the polyline, not beside the road."""
    lengths = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(path, path[1:])]
    total = sum(lengths)
    if not total:
        return path[0]
    target = total * max(0, min(1, fraction))
    for a, b, length in zip(path, path[1:], lengths):
        if length and target <= length:
            return [a[j] + (b[j] - a[j]) * target / length for j in (0, 1)]
        target -= length
    return path[-1]


def sample_jeep_markers(trip, vehicles=(), shapes=None, include_samples=True, jeep_type="any"):
    """Only matching sample jeeps; never fabricate GPS positions for real drivers."""
    if not include_samples:
        return []
    shapes = load_shapes() if shapes is None else shapes
    markers = []
    for leg in trip["legs"]:
        if leg["mode"] != "jeep":
            continue
        path = shapes.get(route_key(leg), {}).get("coordinates")
        if not valid_path(path):
            continue  # Never put a road vehicle on a missing/schematic road.
        fleet = [v for v in vehicles if v["is_sample"] and v["verified"] and not v["ended"]
                 and v["route_id"] == leg["id"] and v["from_stop"] == leg["a"]
                 and (jeep_type == "any" or v["jeep_type"] == jeep_type)]
        for i, jeep in enumerate(fleet):
            remaining = 0 if jeep["full"] else max(0, int(jeep["seats"]))
            last_ride = bool(jeep["last_trip"])
            last_label = "Yes — Huling sakay" if last_ride else "No"
            capacity = f"{remaining}" + (" (Full)" if remaining == 0 else "")
            markers.append({"position": point_along(path, (i + 1) / (len(fleet) + 1)),
                            "vehicle_id": jeep["id"], "plate": jeep["plate"],
                            "passengers_left": remaining, "last_trip": last_ride,
                            "name": jeep["plate"], "detail": f"Sample position · {leg['label']}",
                            "tooltip_text": f"Plate number: {jeep['plate']}\nPassengers who can still fit: {capacity}\nLast ride: {last_label}\nSample position"})
    return markers


def selected_jeep_marker(event, markers):
    """Use fresh marker data; ignore a selected jeep outside the current route."""
    selected = event.get("selection", {}).get("objects", {}).get("sample-jeeps", [])
    if not selected:
        return None
    vehicle_id = selected[0].get("vehicle_id")
    return next((m for m in markers if m["vehicle_id"] == vehicle_id), None)


def fit_view(lines, pins):
    points = [p for line in lines for p in line["path"]] + [p["position"] for p in pins]
    if not points:
        return pdk.ViewState(latitude=14.63, longitude=121.04, zoom=12)
    # Web Mercator uses a 512-pixel world in deck.gl. Fit both dimensions,
    # reserving space for the jeep icons in even a narrow phone viewport.
    def mercator_y(lat):
        radians = math.radians(max(-85, min(85, lat)))
        return (1 - math.log(math.tan(math.pi / 4 + radians / 2)) / math.pi) / 2
    xs = [(p[0] + 180) / 360 for p in points]
    ys = [mercator_y(p[1]) for p in points]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    zoom = min(15, math.log2(min(280 / (512 * max(x1 - x0, 1e-6)), 264 / (512 * max(y1 - y0, 1e-6)))))
    latitude = math.degrees(math.atan(math.sinh(math.pi * (1 - y0 - y1))))
    return pdk.ViewState(latitude=latitude, longitude=(x0 + x1) * 180 - 180, zoom=zoom, pitch=0, bearing=0)


def route_deck(trip, shapes=None, vehicles=(), include_samples=True, jeep_type="any", show_areas=False):
    lines, pins, warnings = map_data(trip, shapes)
    layers = [
        pdk.Layer("PathLayer", id="route-outline", data=lines, get_path="path", get_color=[255, 255, 255, 230], get_width=11, width_units=String("pixels"), width_min_pixels=11, cap_rounded=True, joint_rounded=True),
        pdk.Layer("PathLayer", id="selected-route", data=lines, get_path="path", get_color="color", get_width=6, width_units=String("pixels"), width_min_pixels=6, cap_rounded=True, joint_rounded=True, pickable=True),
        pdk.Layer("ScatterplotLayer", id="stops", data=pins, get_position="position", get_fill_color="color", get_radius=11, radius_units=String("pixels"), stroked=True, get_line_color=[255, 255, 255], line_width_min_pixels=3, pickable=True),
        pdk.Layer("TextLayer", id="stop-numbers", data=pins, get_position="position", get_text="number", get_color=[255, 255, 255], get_size=12, get_text_anchor=String("middle"), get_alignment_baseline=String("center")),
    ]
    common_areas = area_markers(trip) if show_areas else []
    if common_areas:
        layers.append(pdk.Layer("IconLayer", id="loading-areas", data=common_areas,
            icon_atlas=String(AREA_ICON),
            icon_mapping={"board": {"x": 0, "y": 0, "width": 48, "height": 48, "anchorX": 47, "anchorY": 24, "mask": False}, "unload": {"x": 48, "y": 0, "width": 48, "height": 48, "anchorX": 47, "anchorY": 24, "mask": False}},
            get_icon="role", get_position="position", get_size=48, size_units=String("pixels"), pickable=True))
    markers = sample_jeep_markers(trip, vehicles, shapes, include_samples, jeep_type)
    if markers:
        layers.append(pdk.Layer("IconLayer", id="sample-jeeps", data=markers,
            icon_atlas=String(JEEP_ICON),
            icon_mapping={"jeep": {"x": 0, "y": 0, "width": 48, "height": 48, "anchorY": 24, "mask": False}},
            get_icon=String("jeep"), get_position="position", get_size=34,
            size_units=String("pixels"), pickable=True))
    deck = pdk.Deck(layers=layers, initial_view_state=fit_view(lines, pins + common_areas), map_provider="carto", map_style="light", tooltip={"text": "{tooltip_text}", "style": {"maxWidth": "250px", "fontSize": "13px", "lineHeight": "1.5", "whiteSpace": "pre-line"}})
    return deck, warnings
