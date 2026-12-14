"""Edit these small datasets to add places and approved routes.

Routes, distances, travel times and fleet entries are demonstration data.
Fare references were checked on 2026-10-08; they are not automatically scraped.
"""
FARE_SOURCE = "https://www.pna.gov.ph/articles/1284951"
RAIL_SOURCE = "https://www.lrta.gov.ph/tickets-and-fares/"
CHECKED_ON = "2026-10-08"
PLACES = {
    "up": {"name": "UP Diliman · University Avenue", "lat": 14.6548, "lon": 121.0645},
    "shuster": {"name": "UP Diliman · Shuster Gate (Katipunan side)", "lat": 14.65359, "lon": 121.07450},
    "katipunan": {"name": "Katipunan · LRT-2 station", "lat": 14.631, "lon": 121.0735},
    "cubao": {"name": "Cubao · Araneta Center", "lat": 14.6228, "lon": 121.0527},
    "circle": {"name": "Quezon Memorial Circle", "lat": 14.6515, "lon": 121.0495},
    "recto": {"name": "Recto · LRT-2 station", "lat": 14.603, "lon": 120.9838},
    "intramuros": {"name": "Intramuros · Manila Cathedral", "lat": 14.5914, "lon": 120.9736},
    "museum": {"name": "National Museum of Fine Arts", "lat": 14.5869, "lon": 120.9815},
}
# Each connection is bidirectional; driver availability is directional.
CONNECTIONS = [
    {"id": "up-katipunan", "a": "shuster", "b": "katipunan", "mode": "jeep", "label": "UP Shuster Gate – Katipunan", "km": 3.5, "minutes": 14},
    {"id": "up-circle", "a": "up", "b": "circle", "mode": "jeep", "label": "UP Campus – Philcoa (walk to Circle)", "km": 3.2, "minutes": 17},
    {"id": "circle-cubao", "a": "circle", "b": "cubao", "mode": "jeep", "label": "Philcoa – Cubao", "km": 5.5, "minutes": 23},
    {"id": "katipunan-cubao", "a": "katipunan", "b": "cubao", "mode": "train", "label": "LRT-2", "km": 2.5, "minutes": 6, "fare": 8.0},
    {"id": "katipunan-recto", "a": "katipunan", "b": "recto", "mode": "train", "label": "LRT-2", "km": 10.0, "minutes": 25, "fare": 13.0},
    {"id": "cubao-recto", "a": "cubao", "b": "recto", "mode": "train", "label": "LRT-2", "km": 7.5, "minutes": 19, "fare": 11.5},
    {"id": "recto-intramuros", "a": "recto", "b": "intramuros", "mode": "jeep", "label": "Quiapo – Pier (confirm stop with driver)", "km": 3.5, "minutes": 18},
    {"id": "recto-museum", "a": "recto", "b": "museum", "mode": "jeep", "label": "Quiapo – Taft (confirm stop with driver)", "km": 3.1, "minutes": 17},
    {"id": "up-shuster-walk", "a": "up", "b": "shuster", "mode": "walk", "label": "Walk to Shuster Gate", "km": 1.5, "minutes": 20},
    {"id": "intramuros-museum", "a": "intramuros", "b": "museum", "mode": "walk", "label": "Walk via Padre Burgos Avenue", "km": 1.2, "minutes": 18},
]
ROUTES = {c["id"]: c for c in CONNECTIONS if c["mode"] == "jeep"}
SEED_FARES = [
    {"mode": "traditional", "base": 14.0, "per_km": 2.0, "effective": "2026-09-28"},
    {"mode": "modern", "base": 17.0, "per_km": 2.4, "effective": "2026-09-28"},
]
ATTRACTIONS = [
    {"stop": "up", "name": "UP Diliman Sunken Garden", "category": "Outdoors", "description": "Wide lawns and shaded paths for a slower afternoon. Ride to University Avenue, then walk into campus.", "photo": "https://upload.wikimedia.org/wikipedia/commons/c/c8/Sunken_Garden_UP_Diliman_2022.jpg", "credit": "Arius1998 · CC BY-SA 4.0", "source": "https://commons.wikimedia.org/wiki/File:Sunken_Garden_UP_Diliman_2022.jpg"},
    {"stop": "circle", "name": "Quezon Memorial Circle", "category": "Outdoors", "description": "A park and memorial in the middle of Quezon City. Confirm park access and visitor hours before leaving.", "photo": "https://thumb.wikimedia.org/wikipedia/commons/thumb/f/fe/Overview_of_the_Quezon_Memorial_Circle.jpg/960px-Overview_of_the_Quezon_Memorial_Circle.jpg", "credit": "Arius1998 · CC BY-SA 4.0", "source": "https://commons.wikimedia.org/wiki/File:Overview_of_the_Quezon_Memorial_Circle.jpg"},
    {"stop": "museum", "name": "National Museum of Fine Arts", "category": "Arts & culture", "description": "Discover Philippine art and history. Check the official museum schedule before visiting.", "photo": "https://upload.wikimedia.org/wikipedia/commons/e/e5/National_Museum_PH_2021_jwilz.jpg", "credit": "JWilz12345 · CC0 1.0", "source": "https://commons.wikimedia.org/wiki/File:National_Museum_PH_2021_jwilz.jpg"},
]
