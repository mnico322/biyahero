"""Database, permissions and commute calculations (Python standard library only)."""
import argparse
import getpass
import hashlib
import hmac
import math
import os
from pathlib import Path
import re
import secrets
import sqlite3
import time
from datetime import date
from urllib.parse import urlparse

from data import CONNECTIONS, FARE_SOURCE, PLACES, ROUTES, SEED_FARES

DEFAULT_DB = Path(os.getenv("SAKAY_DB", str(Path(__file__).with_name("sakay.db"))))


def connect(path=DEFAULT_DB):
    db = sqlite3.connect(str(path), timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA journal_mode=WAL")
    return db


def init_db(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS users (
      id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL,
      password TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('passenger','driver','reviewer'))
    );
    CREATE TABLE IF NOT EXISTS vehicles (
      id INTEGER PRIMARY KEY, owner_id INTEGER REFERENCES users(id),
      plate TEXT UNIQUE NOT NULL, route_id TEXT NOT NULL,
      from_stop TEXT NOT NULL, jeep_type TEXT NOT NULL,
      verified INTEGER NOT NULL DEFAULT 0, full INTEGER NOT NULL DEFAULT 0,
      last_trip INTEGER NOT NULL DEFAULT 0, ended INTEGER NOT NULL DEFAULT 0,
      seats INTEGER NOT NULL DEFAULT 6, eta INTEGER NOT NULL DEFAULT 5,
      updated_at REAL NOT NULL, is_sample INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS fares (
      id INTEGER PRIMARY KEY, mode TEXT NOT NULL, base REAL NOT NULL,
      per_km REAL NOT NULL, effective TEXT NOT NULL, source TEXT NOT NULL,
      note TEXT NOT NULL, state TEXT NOT NULL CHECK(state IN ('pending','approved','rejected')),
      submitted_by INTEGER REFERENCES users(id), reviewed_by INTEGER REFERENCES users(id),
      review_note TEXT, created_at REAL NOT NULL, reviewed_at REAL
    );
    CREATE TABLE IF NOT EXISTS incidents (
      id INTEGER PRIMARY KEY, location TEXT NOT NULL, kind TEXT NOT NULL,
      detail TEXT NOT NULL, delay INTEGER NOT NULL, active INTEGER NOT NULL DEFAULT 1,
      submitted_by INTEGER NOT NULL REFERENCES users(id), created_at REAL NOT NULL
    );
    CREATE TABLE IF NOT EXISTS login_limits (
      username TEXT PRIMARY KEY, failures INTEGER NOT NULL DEFAULT 0, blocked_until REAL NOT NULL DEFAULT 0
    );
    """)
    # Serialize startup seeding across concurrent browser sessions.
    db.execute("BEGIN IMMEDIATE")
    for fare in SEED_FARES:
        # Match the dated official seed, rather than keeping an outdated seed forever.
        # Driver/reviewer submissions and historical effective dates remain untouched.
        existing = db.execute("SELECT id,base,per_km,source FROM fares WHERE mode=? AND effective=? AND submitted_by IS NULL", (fare["mode"], fare["effective"])).fetchone()
        if not existing:
            db.execute("INSERT INTO fares(mode,base,per_km,effective,source,note,state,created_at,reviewed_at) VALUES(?,?,?,?,?,?,'approved',?,?)", (fare["mode"], fare["base"], fare["per_km"], fare["effective"], FARE_SOURCE, "Published fare update; source checked 2026-10-08", time.time(), time.time()))
        elif (existing["base"], existing["per_km"], existing["source"]) != (fare["base"], fare["per_km"], FARE_SOURCE):
            db.execute("UPDATE fares SET base=?,per_km=?,source=?,note=? WHERE id=?", (fare["base"], fare["per_km"], FARE_SOURCE, "Corrected dated official seed; source checked 2026-10-08", existing["id"]))
    # Same outbound service, corrected boarding stop; preserves owners and status.
    db.execute("UPDATE vehicles SET from_stop='shuster' WHERE route_id='up-katipunan' AND from_stop='up'")
    for index, route in enumerate(ROUTES.values(), start=1):
        for direction, stop in enumerate((route["a"], route["b"])):
            plate = f"DEMO {index:02d}{direction}"
            db.execute("INSERT OR IGNORE INTO vehicles(plate,route_id,from_stop,jeep_type,verified,last_trip,seats,eta,updated_at,is_sample) VALUES(?,?,?,'traditional',1,?,?,?,?,1)", (plate, route["id"], stop, int(index == 2 and direction == 0), 6, 3 + index, time.time()))
    # A full jeep illustrates why arrival estimates must skip unavailable vehicles.
    db.execute("INSERT OR IGNORE INTO vehicles(plate,route_id,from_stop,jeep_type,verified,full,seats,eta,updated_at,is_sample) VALUES('DEMO FULL','up-katipunan','shuster','traditional',1,1,0,1,?,1)", (time.time(),))
    db.commit()


def _user(db, user_id, roles=()):
    user = db.execute("SELECT id,username,role FROM users WHERE id=?", (user_id,)).fetchone()
    if not user or (roles and user["role"] not in roles):
        raise PermissionError("Sign in with an account allowed to perform this action.")
    return dict(user)


def user_by_id(db, user_id):
    try:
        return _user(db, user_id)
    except PermissionError:
        return None


def _password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 600_000).hex()
    return salt + ":" + digest


def create_user(db, username, password, role="passenger", *, allow_reviewer=False):
    username = username.strip().lower()
    if not re.fullmatch(r"[a-z0-9_]{3,32}", username):
        raise ValueError("Username: 3–32 lowercase letters, numbers or underscores.")
    if not isinstance(password, str) or len(password) < 10:
        raise ValueError("Use a password with at least 10 characters.")
    if role not in ("passenger", "driver", "reviewer") or (role == "reviewer" and not allow_reviewer):
        raise PermissionError("Reviewer accounts can only be created from the local command line.")
    try:
        with db:
            result = db.execute("INSERT INTO users(username,password,role) VALUES(?,?,?)", (username, _password_hash(password), role))
        return result.lastrowid
    except sqlite3.IntegrityError as exc:
        raise ValueError("That username is already taken.") from exc


def ensure_demo_reviewer(db, username, password):
    """Bootstrap a cloud reviewer from private configuration, without granting roles to existing users."""
    if not isinstance(username, str) or not re.fullmatch(r"[a-z0-9_]{3,32}", username):
        raise ValueError("Configure a valid lowercase demo reviewer username.")
    if not isinstance(password, str) or len(password) < 16 or password == "REPLACE_WITH_A_LONG_UNIQUE_PASSWORD":
        raise ValueError("Configure a unique reviewer password of at least 16 characters.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        existing = db.execute("SELECT id, role FROM users WHERE username=?", (username,)).fetchone()
        if existing:
            if existing["role"] != "reviewer":
                raise ValueError("Configured reviewer username is already in use by a non-reviewer.")
            return existing["id"]
        return db.execute(
            "INSERT INTO users(username,password,role) VALUES(?,?,'reviewer')",
            (username, _password_hash(password)),
        ).lastrowid


def authenticate(db, username, password):
    username = username.strip().lower()
    limit = db.execute("SELECT * FROM login_limits WHERE username=?", (username,)).fetchone()
    if limit and limit["blocked_until"] > time.time():
        raise ValueError("Too many failed attempts. Try again in a few minutes.")
    user = db.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
    if user:
        salt, expected = user["password"].split(":")
        actual = _password_hash(password, salt).split(":")[1]
        ok = hmac.compare_digest(actual, expected)
    else:
        _password_hash(password)  # Keep unknown-user and wrong-password work similar.
        ok = False
    if not ok:
        failures = (limit["failures"] if limit and limit["blocked_until"] == 0 else 0) + 1
        blocked = time.time() + 300 if failures >= 5 else 0
        with db:
            db.execute("INSERT INTO login_limits(username,failures,blocked_until) VALUES(?,?,?) ON CONFLICT(username) DO UPDATE SET failures=excluded.failures,blocked_until=excluded.blocked_until", (username, failures, blocked))
        raise ValueError("Incorrect username or password.")
    with db:
        db.execute("DELETE FROM login_limits WHERE username=?", (username,))
    return {key: user[key] for key in ("id", "username", "role")}


def register_vehicle(db, user_id, plate, route_id, from_stop, jeep_type):
    _user(db, user_id, ("driver",))
    plate = plate.strip().upper()
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9 -]{2,14}", plate) or plate.startswith("DEMO"):
        raise ValueError("Enter a valid plate (3–15 letters/numbers); DEMO plates are reserved.")
    route = ROUTES.get(route_id)
    if not route or from_stop not in (route["a"], route["b"]) or jeep_type not in ("traditional", "modern"):
        raise ValueError("Select a valid route, direction and jeep type.")
    try:
        with db:
            row = db.execute("INSERT INTO vehicles(owner_id,plate,route_id,from_stop,jeep_type,updated_at) VALUES(?,?,?,?,?,?)", (user_id, plate, route_id, from_stop, jeep_type, time.time()))
        return row.lastrowid
    except sqlite3.IntegrityError as exc:
        raise ValueError("That plate is already registered.") from exc


def verify_vehicle(db, reviewer_id, vehicle_id):
    _user(db, reviewer_id, ("reviewer",))
    with db:
        result = db.execute("UPDATE vehicles SET verified=1 WHERE id=? AND is_sample=0", (vehicle_id,))
        if not result.rowcount:
            raise ValueError("Vehicle not found.")


def update_vehicle(db, user_id, vehicle_id, *, full, last_trip, ended, seats, eta, from_stop=None):
    _user(db, user_id, ("driver",))
    vehicle = db.execute("SELECT * FROM vehicles WHERE id=? AND owner_id=?", (vehicle_id, user_id)).fetchone()
    if not vehicle:
        raise PermissionError("You can only update your own jeep.")
    if not vehicle["verified"]:
        raise PermissionError("A reviewer must verify your jeep first.")
    if type(seats) is not int or type(eta) is not int or not 0 <= seats <= 30 or not 1 <= eta <= 120:
        raise ValueError("Seats must be 0–30; ETA must be 1–120 minutes.")
    if any(type(value) is not bool for value in (full, last_trip, ended)):
        raise ValueError("Status flags must be true or false.")
    from_stop = from_stop or vehicle["from_stop"]
    route = ROUTES[vehicle["route_id"]]
    if from_stop not in (route["a"], route["b"]):
        raise ValueError("Choose a valid direction for this route.")
    full = full or seats == 0
    with db:
        db.execute("UPDATE vehicles SET full=?,last_trip=?,ended=?,seats=?,eta=?,from_stop=?,updated_at=? WHERE id=?", (int(full), int(last_trip), int(ended), 0 if full else seats, eta, from_stop, time.time(), vehicle_id))


def vehicles(db, owner_id=None):
    if owner_id is not None:
        return [dict(r) for r in db.execute("SELECT * FROM vehicles WHERE owner_id=? ORDER BY plate", (owner_id,))]
    return [dict(r) for r in db.execute("SELECT * FROM vehicles WHERE verified=1 ORDER BY is_sample,eta")]


def submit_incident(db, user_id, location, kind, detail, delay):
    _user(db, user_id)
    if location not in PLACES or kind not in ("Accident", "Roadworks", "Heavy traffic"):
        raise ValueError("Choose a listed location and incident type.")
    if not 8 <= len(detail.strip()) <= 500 or type(delay) is not int or not 0 <= delay <= 120:
        raise ValueError("Use 8–500 characters and a delay of 0–120 minutes.")
    with db:
        result = db.execute("INSERT INTO incidents(location,kind,detail,delay,submitted_by,created_at) VALUES(?,?,?,?,?,?)", (location, kind, detail.strip(), delay, user_id, time.time()))
    return result.lastrowid


def incidents(db):
    return [dict(r) for r in db.execute("SELECT * FROM incidents WHERE active=1 AND created_at>? ORDER BY created_at DESC", (time.time() - 3 * 3600,))]


def resolve_incident(db, user_id, incident_id):
    user = _user(db, user_id)
    row = db.execute("SELECT * FROM incidents WHERE id=?", (incident_id,)).fetchone()
    if not row:
        raise ValueError("Report not found.")
    if row["submitted_by"] != user_id and user["role"] != "reviewer":
        raise PermissionError("Only the reporter or a reviewer can resolve this report.")
    with db:
        db.execute("UPDATE incidents SET active=0 WHERE id=?", (incident_id,))


def official_source(url):
    try:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
        return parsed.scheme == "https" and not parsed.username and not parsed.password and host.endswith(".gov.ph")
    except ValueError:
        return False


def submit_fare(db, user_id, mode, base, per_km, effective, source, note):
    _user(db, user_id, ("driver", "reviewer"))
    if mode not in ("traditional", "modern"):
        raise ValueError("Choose traditional or modern.")
    if not all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in (base, per_km)) or not 1 <= base <= 100 or not 0 <= per_km <= 20:
        raise ValueError("Enter valid fare amounts.")
    try:
        date.fromisoformat(effective)
    except (ValueError, TypeError) as exc:
        raise ValueError("Enter a valid effective date.") from exc
    if not official_source(source) or not 8 <= len(note.strip()) <= 500:
        raise ValueError("Include an HTTPS government source and an 8–500 character explanation.")
    with db:
        row = db.execute("INSERT INTO fares(mode,base,per_km,effective,source,note,state,submitted_by,created_at) VALUES(?,?,?,?,?,?,'pending',?,?)", (mode, base, per_km, effective, source.strip(), note.strip(), user_id, time.time()))
    return row.lastrowid


def review_fare(db, reviewer_id, fare_id, approve, note):
    _user(db, reviewer_id, ("reviewer",))
    if type(approve) is not bool or not 8 <= len(note.strip()) <= 500:
        raise ValueError("Record an 8–500 character verification note.")
    with db:
        row = db.execute("SELECT * FROM fares WHERE id=? AND state='pending'", (fare_id,)).fetchone()
        if not row:
            raise ValueError("This proposal is missing or already reviewed.")
        if row["submitted_by"] == reviewer_id:
            raise PermissionError("A second reviewer must approve your own proposal.")
        # Approved future-dated rates remain inactive until their effective date.
        updated = db.execute("UPDATE fares SET state=?,reviewed_by=?,review_note=?,reviewed_at=? WHERE id=? AND state='pending'", ("approved" if approve else "rejected", reviewer_id, note.strip(), time.time(), fare_id))
        if updated.rowcount != 1:
            raise ValueError("Another reviewer already processed this proposal.")


def fare_rules(db, on_date=None):
    today = on_date or date.today().isoformat()
    result = {}
    for row in db.execute("SELECT * FROM fares WHERE state='approved' AND effective<=? ORDER BY effective DESC, reviewed_at DESC, id DESC", (today,)):
        result.setdefault(row["mode"], dict(row))
    return result


def fare_proposals(db):
    return [dict(r) for r in db.execute("SELECT fares.*,users.username FROM fares LEFT JOIN users ON users.id=fares.submitted_by WHERE submitted_by IS NOT NULL ORDER BY created_at DESC")]


def available_vehicle(fleet, leg, jeep_type="any", now=None, include_samples=True):
    now = now or time.time()
    candidates = [v for v in fleet if v["verified"] and v["route_id"] == leg["id"] and v["from_stop"] == leg["a"] and not v["full"] and not v["ended"] and v["seats"] > 0 and (jeep_type == "any" or v["jeep_type"] == jeep_type) and ((v["is_sample"] and include_samples) or (not v["is_sample"] and now - v["updated_at"] < 1800))]
    # Prefer real driver updates; use samples only when the demo switch is on.
    return min(candidates, key=lambda v: (v["is_sample"], v["eta"])) if candidates else None


def estimate_jeep_fare(km, rule, discount=False):
    # Conservative whole-km estimate, not an exact official stop-to-stop matrix.
    total = rule["base"] + max(0, math.ceil(km) - 4) * rule["per_km"]
    return round(total * (0.8 if discount else 1.0), 2)


def plan_trips(db, origin, destination, *, discount=False, jeep_type="any", include_samples=True):
    if origin not in PLACES or destination not in PLACES:
        raise ValueError("Choose listed places.")
    if origin == destination:
        return []
    fleet, alerts, fares = vehicles(db), incidents(db), fare_rules(db)
    paths = []

    def dfs(stop, visited, path):
        if stop == destination:
            paths.append(path)
            return
        if len(path) >= 4:
            return
        for connection in CONNECTIONS:
            next_stop = connection["b"] if connection["a"] == stop else connection["a"] if connection["b"] == stop else None
            if not next_stop or next_stop in visited:
                continue
            if path and path[-1]["mode"] == "train" and connection["mode"] == "train":
                continue  # Direct rail edges already price a single continuous journey.
            dfs(next_stop, visited | {next_stop}, path + [{**connection, "a": stop, "b": next_stop}])

    dfs(origin, {origin}, [])
    trips = []
    for path in paths:
        total_fare = ride_minutes = wait_minutes = 0
        priced_legs, affected = [], set()
        available = True
        for leg in path:
            vehicle, wait, fare = None, 0, 0
            if leg["mode"] == "jeep":
                vehicle = available_vehicle(fleet, leg, jeep_type, include_samples=include_samples)
                vehicle_type = vehicle["jeep_type"] if vehicle else ("modern" if jeep_type == "modern" else "traditional")
                rule = fares.get(vehicle_type)
                if not rule:
                    raise ValueError("No approved fare is available for this jeep type.")
                fare = estimate_jeep_fare(leg["km"], rule, discount)
                wait = vehicle["eta"] if vehicle else None
                available = available and vehicle is not None
            elif leg["mode"] == "train":
                fare, wait = leg["fare"], 6  # Demonstration wait; not a live station feed.
            if leg["mode"] != "walk":
                affected.update(alert["id"] for alert in alerts if alert["location"] in (leg["a"], leg["b"]))
            total_fare += fare
            ride_minutes += leg["minutes"]
            wait_minutes += wait or 0
            priced_legs.append({**leg, "vehicle": vehicle, "wait": wait, "fare": fare})
        delay = sum(a["delay"] for a in alerts if a["id"] in affected)
        trips.append({"legs": priced_legs, "fare": round(total_fare, 2), "minutes": ride_minutes + wait_minutes + delay if available else None, "delay": delay, "transfers": max(0, sum(l["mode"] != "walk" for l in path) - 1), "available": available})
    return sorted(trips, key=lambda t: (not t["available"], t["minutes"] or float("inf"), t["fare"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create the first fare reviewer without putting a password in source code.")
    parser.add_argument("command", choices=["create-admin"])
    parser.add_argument("--username", default="admin")
    args = parser.parse_args()
    password = getpass.getpass("Reviewer password (10+ characters): ")
    if password != getpass.getpass("Confirm password: "):
        parser.error("Passwords do not match.")
    db = connect()
    init_db(db)
    try:
        create_user(db, args.username, password, "reviewer", allow_reviewer=True)
        print(f"Reviewer '{args.username}' created. Sign in through the app.")
    except (ValueError, PermissionError) as error:
        parser.error(str(error))
    finally:
        db.close()
