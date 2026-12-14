"""Source-backed common jeep areas, not an official live stop registry.

Coordinates identify areas only. Unknown curbs have no pin rather than an
invented precise position. Guides are explicitly directional and keep sources.
"""
from pathlib import Path
from urllib.parse import urlencode

CHECKED_ON = "2026-10-14"
ASSET_ROOT = Path(__file__).with_name("assets") / "loading_areas"
UP_DIRECTIONS = "https://upd.edu.ph/directions-to-upd/"
UP_GATE_MAP = "https://upd.edu.ph/wp-content/uploads/2022/09/Memo-LMTB-22-04-Traffic-Scheme-on-Campus-effect-5-Sept22.pdf"
VENUE_GUIDE = "https://sites.google.com/site/pscellbiology/events/conventions/17th-annual-meeting/2026_travel-to-venue"
UP_TOWN_GUIDE = "https://math.upd.edu.ph/seamsschoolmanila2022/?page_id=9"
CUBAO_GUIDE = "https://aranetacity.com/transport/Jeepney-Terminal"
CUBAO_PHILCOA_GUIDE = "https://www.philippinebeaches.org/cubao-transport-terminal-guide/"
QUIAPO_GUIDE = "https://moovitapp.com/index/en/public_transit-Quiapo_Church-Manila-site_46065952-1022"
ANDA_GUIDE = "https://moovitapp.com/index/en/public_transit-Jeep_Stop_Intramuros-Manila-site_29476113-1022"
MUSEUM_GUIDE = "https://moovitapp.com/index/en/public_transit-National_Museum_Of_Fine_Arts-Manila-site_9859781-1022"
PIER_COMMUNITY = "https://www.reddit.com/r/HowToGetTherePH/comments/1q95kax/quiapo_to_intramuros/"

PHOTOS = {
    "katipunan": {
        "file": "katipunan_flyover.png", "author": "RFNirmala", "date": "2025-03-24",
        "licence": "CC0 1.0", "licence_url": "https://creativecommons.org/publicdomain/zero/1.0/",
        "source": "https://commons.wikimedia.org/wiki/File:Aurora-Katipunan_Intersection_24Mar2025.png",
        "caption": "Flyover/intersection landmark reference; not a close-up of the current jeep queue.",
        "changes": "Resized preview supplied by Wikimedia Commons; no AI generation or content editing.",
    },
    "philcoa": {
        "file": "philcoa_puv_stop.jpg", "author": "P1898", "date": "2026-05-03",
        "licence": "CC BY 4.0", "licence_url": "https://creativecommons.org/licenses/by/4.0/",
        "source": "https://commons.wikimedia.org/wiki/File:PUV_stop_Philcoa_May_3_2026_along_Commonwealth_Avenue.jpg",
        "caption": "Commonwealth roadside PUV stop at Philcoa. This is not the separate UP-Philcoa terminal.",
        "changes": "Original photograph, unmodified; no AI generation or content editing.",
    },
}

AREAS = {
    "katipunan_terminal": {
        "name": "Katipunan flyover jeepney terminal", "city": "Quezon City",
        "landmark": "Under the flyover at Katipunan Avenue / Aurora Boulevard.",
        "instruction": "Use the UP-KATIPUNAN queue. From LRT-2, leave by the north/St. Bridget side and walk to the terminal. Ask whether the jeep enters campus or ends at a gate.",
        "position": [121.0742, 14.6315], "pin_note": "Approximate intersection/terminal area; queue location is not surveyed.",
        "evidence": "University directions + 2026 venue guide", "source": UP_DIRECTIONS,
        "extra_sources": [VENUE_GUIDE], "photo": "katipunan",
        "map_query": "Katipunan UP Jeepney Terminal Aurora Boulevard Quezon City",
    },
    "shuster_gate": {
        "name": "Shuster Gate — Katipunan-side area", "city": "Quezon City",
        "landmark": "Shuster Street meets Katipunan Avenue, near the UP Town Center area.",
        "instruction": "For this app's gate-side service, confirm the current UP-KATIPUNAN loading curb with the driver. A gate exit is not proof of a designated loading bay. Do not assume campus-entry jeeps unload here.",
        "position": [121.0745, 14.65359], "pin_note": "Existing approximate gate-side pin; exact loading curb needs confirmation.",
        "evidence": "User-specified service; university map confirms the gate/exit", "source": UP_GATE_MAP,
        "extra_sources": [], "photo": None,
        "map_query": "Shuster Gate UP Diliman Katipunan Avenue",
    },
    "up_campus_sheds": {
        "name": "UP campus — signed UP-Philcoa waiting sheds", "city": "Quezon City",
        "landmark": "Campus stops serving the UP-PHILCOA route; find the nearest signed shed.",
        "instruction": "Check the UP-PHILCOA signboard and ask for the nearest active shed to University Avenue. Campus circulation can change; no exact shed position is claimed here.",
        "position": None, "pin_note": "No pin: the current nearest loading shed has not been confirmed.",
        "evidence": "University route guidance; curb confirmation needed", "source": UP_DIRECTIONS,
        "extra_sources": [], "photo": None,
        "map_query": "UP Diliman UP Philcoa jeepney waiting shed University Avenue",
    },
    "philcoa_up_terminal": {
        "name": "UP-Philcoa terminal — behind the old Jollibee", "city": "Quezon City",
        "landmark": "The campus-bound terminal behind the closed Jollibee in the Philcoa area.",
        "instruction": "Use the footbridge to reach the UP-bound terminal side. Find the UP-PHILCOA queue and confirm the trip enters campus. This terminal is separate from the Commonwealth roadside PUV stops.",
        "position": None, "pin_note": "No precise terminal pin: use the landmark and current map search.",
        "evidence": "2026 venue commuting guide + university directions", "source": VENUE_GUIDE,
        "extra_sources": [UP_DIRECTIONS], "photo": None,
        "map_query": "UP Philcoa Jeepney Terminal Quezon City",
    },
    "philcoa_roadside": {
        "name": "Philcoa — Commonwealth roadside PUV stops", "city": "Quezon City",
        "landmark": "Commonwealth Avenue near the Philcoa footbridge / Petron area.",
        "instruction": "Ask for the stop serving your destination and use the footbridge when crossing. For Cubao, confirm a CUBAO signboard. For UP, transfer to the separate UP-Philcoa terminal.",
        "position": [121.05336, 14.65400], "pin_note": "Area between mapped roadside stops; not a specific loading lane.",
        "evidence": "University transfer guidance + mapped roadside stops", "source": UP_DIRECTIONS,
        "extra_sources": ["https://www.openstreetmap.org/node/7836404784", "https://www.openstreetmap.org/node/7899110319"],
        "photo": "philcoa", "map_query": "Philcoa PUV stop Commonwealth Avenue Quezon City",
    },
    "cubao_romulo": {
        "name": "Cubao — General Romulo Avenue jeep corridor", "city": "Quezon City",
        "landmark": "General Romulo Avenue in Araneta City, around the Aurora Boulevard side.",
        "instruction": "Look for Philcoa/Lagro/Fairview-bound jeeps and confirm Philcoa with the dispatcher. UP transfers happen at Philcoa. Different Cubao routes use different queues; this is not a bus-port boarding instruction.",
        "position": None, "pin_note": "No pin: the avenue listing does not establish an exact current queue.",
        "evidence": "Araneta City terminal listing + 2025 commuting guide", "source": CUBAO_GUIDE,
        "extra_sources": [CUBAO_PHILCOA_GUIDE], "photo": None,
        "map_query": "General Romulo Avenue jeepney terminal Cubao Aurora Boulevard",
    },
    "quiapo_southbound": {
        "name": "Quiapo — Quezon Boulevard, church-side/southbound area", "city": "Manila",
        "landmark": "Quezon Boulevard alongside Quiapo Church, heading toward Lawton.",
        "instruction": "For Intramuros, confirm PIER 15 and ask whether the trip reaches Anda/A. Soriano. For the museum, confirm TAFT and the Finance Road drop-off. Some Pier trips turn back early.",
        "position": None, "pin_note": "No exact curb pin: loading arrangements and cutting trips need driver confirmation.",
        "evidence": "Transit stop listing + community direction reports", "source": QUIAPO_GUIDE,
        "extra_sources": [PIER_COMMUNITY], "photo": None,
        "map_query": "Quezon Boulevard Quiapo Church southbound jeepney stop Manila",
    },
    "quiapo_northbound": {
        "name": "Quiapo — Quezon Boulevard, opposite/church area", "city": "Manila",
        "landmark": "The Quiapo stop area along Quezon Boulevard on the return direction.",
        "instruction": "Confirm QUIAPO with the driver and the intended drop-off side. Walk onward to Recto LRT-2 if needed; the church-area stop is not the station entrance.",
        "position": None, "pin_note": "No exact curb pin: confirm the return trip's actual drop-off.",
        "evidence": "Transit stop listing; direction/curb confirmation needed", "source": QUIAPO_GUIDE,
        "extra_sources": [], "photo": None,
        "map_query": "Quiapo Quezon Boulevard northbound jeepney stop Manila",
    },
    "anda_circle": {
        "name": "Anda Circle / Bonifacio Drive — Intramuros access", "city": "Manila",
        "landmark": "Anda Circle beside the Intramuros/Port Area edge.",
        "instruction": "A common Pier-route access area. Confirm Anda or A. Soriano with the driver, then walk to Manila Cathedral. For the return trip, ask for QUIAPO; not every Pier jeep follows the same return route.",
        "position": [120.97082, 14.59066], "pin_note": "Approximate roundabout area, not the exact queue or a place to stand in traffic.",
        "evidence": "Transit stop listing + community report", "source": ANDA_GUIDE,
        "extra_sources": [PIER_COMMUNITY, "https://www.openstreetmap.org/way/643266980"], "photo": None,
        "map_query": "Anda Circle jeepney stop Intramuros Manila",
    },
    "taft_finance": {
        "name": "Taft Avenue / Finance Road–Ayala Boulevard area", "city": "Manila",
        "landmark": "The Taft junction near Finance Road and Ayala Boulevard.",
        "instruction": "For Fine Arts, ask the Taft jeep's driver for Finance Road, then walk to the Padre Burgos entrance. For the return, confirm a QUIAPO-bound jeep and the correct roadside stop. The museum doorway is not a jeep terminal.",
        "position": None, "pin_note": "No exact loading curb pin: the street-side stop depends on direction.",
        "evidence": "Transit access listing + commuter descriptions", "source": MUSEUM_GUIDE,
        "extra_sources": ["https://www.reddit.com/r/HowToGetTherePH/comments/14evgd2/jeep_national_museum/"], "photo": None,
        "map_query": "Taft Avenue Finance Road Ayala Boulevard jeepney stop Manila",
    },
    "up_town_center": {
        "name": "UP Town Center — Katipunan frontage stop", "city": "Quezon City",
        "landmark": "Katipunan Avenue in front of UP Town Center, near the footbridge.",
        "instruction": "UP's visitor guide identifies a jeep stop at the mall frontage. Ask whether your jeep serves this stop and which side to use; a mall entrance itself is not a boarding pin.",
        "position": None, "pin_note": "No exact curb pin: frontage and direction must be confirmed.",
        "evidence": "University visitor guidance (2022)", "source": UP_TOWN_GUIDE,
        "extra_sources": [], "photo": None,
        "map_query": "UP Town Center Katipunan Avenue jeepney stop",
    },
}

# Explicit forward and return instructions; do not blindly reverse road-side stops.
GUIDES = {
    ("up-katipunan", "shuster"): {"board": "shuster_gate", "unload": "katipunan_terminal", "nearby": ["up_town_center"], "note": "This app uses the gate-side service you specified. Confirm the curb before boarding; campus-entry variants differ."},
    ("up-katipunan", "katipunan"): {"board": "katipunan_terminal", "unload": "shuster_gate", "nearby": ["up_town_center"], "note": "Ask whether the driver can drop you at Shuster. Campus-entry services may use Magsaysay instead; do not assume this gate-side drop-off."},
    ("up-circle", "up"): {"board": "up_campus_sheds", "unload": "philcoa_up_terminal", "nearby": ["philcoa_roadside"], "note": "Philcoa is a transfer area, not the centre of Quezon Memorial Circle. Walk onward to the park using its pedestrian access."},
    ("up-circle", "circle"): {"board": "philcoa_up_terminal", "unload": "up_campus_sheds", "nearby": ["philcoa_roadside"], "note": "Walk from the Circle to Philcoa first; the campus-bound UP terminal is a separate queue."},
    ("circle-cubao", "circle"): {"board": "philcoa_roadside", "unload": "cubao_romulo", "nearby": [], "note": "Confirm CUBAO and the actual terminal before boarding. Cubao-Arayat/P.A. Bernardo and Araneta/General Romulo are different route variants."},
    ("circle-cubao", "cubao"): {"board": "cubao_romulo", "unload": "philcoa_roadside", "nearby": ["philcoa_up_terminal"], "note": "Confirm a Philcoa stop before riding a Lagro/Fairview jeep. Transfer at Philcoa for UP or walk onward to the Circle."},
    ("recto-intramuros", "recto"): {"board": "quiapo_southbound", "unload": "anda_circle", "nearby": [], "note": "Walk from Recto LRT-2 to the confirmed Quiapo boarding area. Ask whether the Pier jeep completes the trip; access walks are not included in the demo time."},
    ("recto-intramuros", "intramuros"): {"board": "anda_circle", "unload": "quiapo_northbound", "nearby": [], "note": "Walk from Manila Cathedral to the confirmed Pier/Anda stop. Check QUIAPO, then walk to Recto LRT-2 if needed."},
    ("recto-museum", "recto"): {"board": "quiapo_southbound", "unload": "taft_finance", "nearby": [], "note": "Confirm TAFT rather than a different Mabini/Pier variant. Walk from Recto to the boarding area and from Finance Road to Fine Arts; these access walks are outside the demo time."},
    ("recto-museum", "museum"): {"board": "taft_finance", "unload": "quiapo_northbound", "nearby": [], "note": "Walk from Fine Arts to the Taft-side stop and confirm QUIAPO. Walk onward to Recto LRT-2 after unloading."},
}


def guide_for_leg(leg):
    return GUIDES.get((leg.get("id"), leg.get("a"))) if leg.get("mode") == "jeep" else None


def map_search(area):
    return "https://www.google.com/maps/search/?" + urlencode({"api": 1, "query": area["map_query"]})


def photo_path(area):
    photo = PHOTOS.get(area.get("photo"))
    path = ASSET_ROOT / photo["file"] if photo else None
    return path if path and path.is_file() else None


def area_markers(trip):
    markers, seen = [], set()
    for leg in trip.get("legs", []):
        guide = guide_for_leg(leg)
        if not guide:
            continue
        for role, letter, color in (("board", "B", [20, 117, 176]), ("unload", "U", [191, 112, 23])):
            area_id = guide[role]
            area = AREAS[area_id]
            if area["position"] is None or (area_id, role) in seen:
                continue
            seen.add((area_id, role))
            markers.append({"area_id": area_id, "role": role, "letter": letter, "color": color,
                            "position": area["position"], "name": area["name"],
                            "tooltip_text": f"{'Boarding' if role == 'board' else 'Unloading'} area: {area['name']}\n{area['pin_note']}\nTap for the stop guide."})
    return markers


def selected_area_marker(event, markers):
    picked = event.get("selection", {}).get("objects", {}).get("loading-areas", [])
    if not picked:
        return None
    return next((m for m in markers if (m["area_id"], m["role"]) == (picked[0].get("area_id"), picked[0].get("role"))), None)
