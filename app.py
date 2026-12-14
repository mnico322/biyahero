"""Run with: python -m streamlit run app.py"""
from datetime import date, datetime
import sqlite3
import streamlit as st
from mobile_ui import apply_phone_style
from route_map import route_deck, selected_jeep_marker
from loading_areas import area_markers, selected_area_marker
from loading_ui import render_area, render_leg_guide, directory_page

import core
from data import ATTRACTIONS, CHECKED_ON, PLACES, RAIL_SOURCE, ROUTES

PAGES = ["Plan a ride", "Road alerts", "Discover places", "Driver hub", "Fares & review"]


def place_name(stop):
    return PLACES[stop]["name"]


def money(amount):
    return f"₱{amount:,.2f}"


def ride_modes(trip):
    labels = {"jeep": "Jeep", "train": "LRT-2", "walk": "Walk"}
    return " + ".join(dict.fromkeys(labels[leg["mode"]] for leg in trip["legs"]))


def fare_breakdown(trip):
    labels = {"jeep": "Jeep", "train": "LRT-2"}
    return " + ".join(f"{labels[leg['mode']]} {money(leg['fare'])}" for leg in trip["legs"] if leg["mode"] != "walk")


def current_user(db):
    return core.user_by_id(db, st.session_state.get("user_id"))


def saved(message):
    st.session_state["flash"] = message
    st.rerun()


def act(function, *args, message="Saved.", **kwargs):
    try:
        function(*args, **kwargs)
        saved(message)
    except (ValueError, PermissionError, sqlite3.Error) as exc:
        st.error(str(exc))


def account_panel(db):
    user = current_user(db)
    with st.expander("👤 Account & settings", expanded=False):
        if user:
            st.write(f"Signed in as **{user['username']}**")
            st.caption(f"Role: {user['role']}")
            if st.button("Sign out"):
                st.session_state.pop("user_id", None)
                saved("Signed out.")
        else:
            sign_in, register = st.tabs(["Sign in", "Register"])
            with sign_in, st.form("login"):
                username = st.text_input("Username", key="login_username")
                password = st.text_input("Password", type="password", key="login_password")
                if st.form_submit_button("Sign in", type="primary"):
                    try:
                        signed_in = core.authenticate(db, username, password)
                        st.session_state.user_id = signed_in["id"]
                        saved("Signed in.")
                    except ValueError as exc:
                        st.error(str(exc))
            with register, st.form("register"):
                username = st.text_input("New username")
                password = st.text_input("New password (10+ characters)", type="password")
                role = st.selectbox("Account type", ["passenger", "driver"])
                if st.form_submit_button("Create account"):
                    try:
                        st.session_state.user_id = core.create_user(db, username, password, role)
                        saved("Account created.")
                    except (ValueError, PermissionError) as exc:
                        st.error(str(exc))
        st.divider()
        st.caption("Updates refresh every 30 seconds. You can also refresh manually.")
        if st.button("Refresh updates"):
            st.rerun()
        st.caption("A demonstration prototype. Fleet samples and route distances are illustrative; no GPS feed is connected. Demo accounts and reports may reset on cloud hosting.")


def remember_trip():
    st.session_state.trip_origin = st.session_state.origin
    st.session_state.trip_destination = st.session_state.destination


def plan_page(db):
    st.title("Saan tayo?")
    st.write("Find your ride. Know the signboard and fare before boarding.")
    left, right = st.columns([1, 1])
    with left:
        origin = st.selectbox("From", list(PLACES), format_func=place_name, index=list(PLACES).index(st.session_state.trip_origin), key="origin", on_change=remember_trip)
    with right:
        destination = st.selectbox("To", list(PLACES), format_func=place_name, index=list(PLACES).index(st.session_state.trip_destination), key="destination", on_change=remember_trip)
    a, b, c = st.columns(3)
    with a:
        discount = st.checkbox("20% student / senior / PWD jeep discount", key="discount")
    with b:
        jeep_type = st.selectbox("Jeep type", ["any", "traditional", "modern"])
    with c:
        sort = st.selectbox("Prioritize", ["Fastest", "Lowest fare", "Fewest transfers"])
    samples = st.toggle("Include clearly labelled sample jeeps", value=True)
    st.caption("Rail fares use Beep; the extra jeep discount is not applied to rail again. Walk times, distances and waits are approximate.")
    request = (origin, destination, discount, jeep_type, samples)
    if st.button("Find my route", type="primary", width="stretch", key="find_route"):
        st.session_state.requested_route = request
    if origin == destination:
        st.info("You are already there. Choose a different destination.")
        return
    if st.session_state.get("requested_route") != request:
        st.info("Choose your stops, then tap Find my route to see the path and jeeps.")
        deck, _ = route_deck({"legs": []})
        with st.container(key="route_map"):
            st.pydeck_chart(deck, height=320, key="journey_map", alt="Metro Manila map. Request a route to show jeep positions.")
        return
    trips = core.plan_trips(db, origin, destination, discount=discount, jeep_type=jeep_type, include_samples=samples)
    if sort == "Lowest fare":
        trips.sort(key=lambda t: (not t["available"], t["fare"]))
    elif sort == "Fewest transfers":
        trips.sort(key=lambda t: (not t["available"], t["transfers"], t["minutes"] or float("inf")))
    if not trips:
        st.info("There is no connection in this small demo network.")
        return
    shown = trips[:4]
    signature = (origin, destination, discount, jeep_type, sort, samples)
    if st.session_state.get("route_signature") != signature:
        st.session_state.route_signature = signature
        st.session_state.selected_route = 0
    if st.session_state.get("selected_route", 0) >= len(shown):
        st.session_state.selected_route = 0
    selected = st.selectbox(
        "Highlight this route", list(range(len(shown))), key="selected_route",
        format_func=lambda i: f"Option {i + 1} · {ride_modes(shown[i])} · {money(shown[i]['fare'])} · " +
        (f"~{shown[i]['minutes']} min" if shown[i]["available"] else "arrival unknown"),
    )
    chosen = shown[selected]
    st.caption("Fare total: " + fare_breakdown(chosen) + " = " + money(chosen["fare"]))
    st.caption("Jeep prices include the selected 20% discount." if discount else "Regular jeep fares — no student/senior/PWD discount applied.")
    if any(leg["id"] == "up-katipunan" for leg in chosen["legs"]):
        st.info("Board the Katipunan jeep at Shuster Gate, on the Katipunan side. The walk inside campus is shown separately.")
    show_areas = st.toggle("Show boarding / unloading area pins", value=True, key="show_area_pins")
    deck, missing = route_deck(chosen, show_areas=show_areas, vehicles=core.vehicles(db), include_samples=samples, jeep_type=jeep_type)
    with st.container(key="route_map"):
        event = st.pydeck_chart(deck, height=320, key="journey_map", on_select="rerun", selection_mode="single-object", alt="Highlighted route. Tap a jeep for its plate, remaining capacity and last-ride status.")
        markers = next((layer.data for layer in deck.layers if layer.id == "sample-jeeps"), [])
        jeep = selected_jeep_marker(event, markers)
        if jeep:
            with st.container(border=True, key="selected_jeep_popup"):
                st.markdown("**Jeep details**")
                st.write(f"**Plate number:** {jeep['plate']}")
                full = " (Full)" if jeep["passengers_left"] == 0 else ""
                st.write(f"**Passengers who can still fit:** {jeep['passengers_left']}{full}")
                st.write("**Last ride:** " + ("Yes — Huling sakay" if jeep["last_trip"] else "No"))
                if jeep["last_trip"]:
                    st.caption("The driver's final trip before going home.")
                st.caption("Sample position · Tap empty map space to deselect.")
        area = selected_area_marker(event, area_markers(chosen) if show_areas else [])
        if area:
            with st.container(border=True, key="selected_loading_area"):
                render_area(area["area_id"], area["role"])
    st.markdown('<div class="route-legend"><span class="jeep">● Jeep</span><span class="train">● LRT-2</span><span class="walk">● Walk</span></div>', unsafe_allow_html=True)
    if show_areas:
        st.caption("B = boarding area · U = unloading area. Tap an area pin for directions and sources. Pins are approximate; access walks may be outside the demo estimate.")
    if missing:
        st.caption("Dashed paths are schematic: road geometry is unavailable for " + "; ".join(missing) + ".")
    if samples:
        st.caption("Jeep icons show sample positions on this route, not live GPS. Hover for details. Tap a jeep to keep its plate, remaining capacity and last-ride status in a card below the map.")
    st.caption("Road paths are routing demos, not verified jeep franchise routes. Purple rail connections are illustrative.")
    st.markdown("[© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · [Routing: OSRM / FOSSGIS](https://routing.openstreetmap.de/about.html) · [Fix the map](https://www.openstreetmap.org/fixthemap)")
    st.subheader("Your selected ride")
    with st.container(border=True):
        duration = f"~{chosen['minutes']} min" if chosen["available"] else "Arrival unknown"
        st.markdown(f"### {duration} · {money(chosen['fare'])}")
        st.caption(f"Option {selected + 1} · {chosen['transfers']} transfer(s) · estimated fare")
        if not chosen["available"]:
            st.warning("At least one leg has no available jeep report. An arrival time cannot be promised.")
        if chosen["delay"]:
            st.warning(f"Includes +{chosen['delay']} minutes from unverified community reports.")
        for number, leg in enumerate(chosen["legs"], 1):
            icon = {"jeep": "🚌", "train": "🚆", "walk": "🚶"}[leg["mode"]]
            st.markdown(f"**{number}. {icon} {leg['label']}**")
            st.write(f"{place_name(leg['a'])} → {place_name(leg['b'])}")
            st.caption(f"~{leg['minutes']} min travel · {money(leg['fare'])}")
            if leg["mode"] == "jeep":
                st.write(f"Look for this signboard: **{leg['label']}**")
                render_leg_guide(leg)
                vehicle = leg["vehicle"]
                if vehicle:
                    st.write(f"Plate: **{vehicle['plate']}** · {vehicle['seats']} seats · ~{vehicle['eta']} min arrival")
                    st.caption("Sample jeep and simulated arrival" if vehicle["is_sample"] else "Driver-reported arrival; not GPS tracking")
                    if vehicle["last_trip"]:
                        st.warning("HULING SAKAY — the driver's last trip before going home. Do not expect a return trip.")
                else:
                    st.info("No recent available jeep for this direction. Full/off-duty/stale jeeps are excluded.")
            elif leg["mode"] == "train":
                direction = "Recto" if PLACES[leg["b"]]["lon"] < PLACES[leg["a"]]["lon"] else "Antipolo"
                st.write(f"Board **LRT-2 toward {direction}**. Estimated wait: 6 minutes (sample).")
            st.divider()
    with st.expander("Compare other ride options"):
        for index, trip in enumerate(shown):
            if index == selected:
                continue
            duration = f"~{trip['minutes']} min" if trip["available"] else "Arrival unknown"
            st.write(f"**Option {index + 1} · {ride_modes(trip)} · {duration} · {money(trip['fare'])}**")
            st.caption(" → ".join(leg["label"] for leg in trip["legs"]))
        st.caption("Use ‘Highlight this route’ above to display an alternative on the map.")
    st.link_button("Official LRT-2 fare matrices", RAIL_SOURCE)
    st.info("This is a small demonstration network. Confirm the real signboard, boarding point and stop with the driver.")


def alerts_page(db, user):
    st.title("Road alerts")
    st.caption("Community reports are unverified and expire after 3 hours. Call 911 for an emergency.")
    if user:
        with st.expander("Report an accident or road issue"):
            with st.form("report_incident"):
                location = st.selectbox("Nearest location", list(PLACES), format_func=place_name)
                kind = st.selectbox("What happened?", ["Accident", "Roadworks", "Heavy traffic"])
                detail = st.text_area("Details (8–500 characters)", max_chars=500)
                delay = st.number_input("Estimated delay (minutes)", min_value=0, max_value=120, value=10)
                if st.form_submit_button("Submit report", type="primary"):
                    act(core.submit_incident, db, user["id"], location, kind, detail, int(delay), message="Road report saved.")
    else:
        st.info("Sign in to report an incident.")
    active = core.incidents(db)
    if not active:
        st.success("No active community reports.")
        return
    st.map([{"lat": PLACES[r["location"]]["lat"], "lon": PLACES[r["location"]]["lon"]} for r in active], height=300)
    for report in active:
        with st.container(border=True):
            st.subheader(f"{report['kind']} · {place_name(report['location'])}")
            st.write(report["detail"])
            st.caption(f"Unverified · estimated delay +{report['delay']} min · reported {datetime.fromtimestamp(report['created_at']).strftime('%Y-%m-%d %H:%M')} (server time)")
            if user and (user["id"] == report["submitted_by"] or user["role"] == "reviewer"):
                if st.button("Mark resolved", key=f"resolve-{report['id']}"):
                    act(core.resolve_incident, db, user["id"], report["id"], message="Report resolved; it no longer affects estimates.")


def visit_place(stop):
    origin = st.session_state.get("trip_origin", "up")
    if origin == stop:
        origin = "cubao" if stop == "up" else "up"
    st.session_state.trip_origin = origin
    st.session_state.trip_destination = stop
    st.session_state.origin = origin
    st.session_state.destination = stop
    st.session_state.page = "Plan a ride"


def tourism_page():
    st.title("A ride away from something good")
    category = st.selectbox("Type of place", ["All", "Outdoors", "Arts & culture"])
    for attraction in ATTRACTIONS:
        if category != "All" and category != attraction["category"]:
            continue
        with st.container(border=True):
            photo, detail = st.columns([1, 1.5])
            with photo:
                st.image(attraction["photo"], width="stretch")
                st.caption(f"Photo: {attraction['credit']}")
                st.link_button("Photo source & licence", attraction["source"])
            with detail:
                st.subheader(attraction["name"])
                st.caption(attraction["category"])
                st.write(attraction["description"])
                if st.button("Plan a ride here", key=f"visit-{attraction['stop']}", on_click=visit_place, args=(attraction["stop"],)):
                    st.rerun()


def discover_page():
    places, loading = st.tabs(["Places to visit", "Jeep loading areas"])
    with places:
        tourism_page()
    with loading:
        directory_page()


def driver_page(db, user):
    st.title("Driver hub")
    if not user or user["role"] != "driver":
        st.info("Register or sign in as a driver to manage your jeep.")
        return
    with st.expander("Register a jeep"):
        # Route choice is outside the form so the direction options update immediately.
        route_id = st.selectbox("Route", list(ROUTES), format_func=lambda r: ROUTES[r]["label"])
        route = ROUTES[route_id]
        with st.form("register_vehicle"):
            plate = st.text_input("Plate number", max_chars=15)
            jeep_type = st.selectbox("Vehicle type", ["traditional", "modern"])
            direction = st.selectbox("Travelling from", [route["a"], route["b"]], format_func=place_name)
            st.caption("A reviewer must verify your plate and route before it appears to passengers.")
            if st.form_submit_button("Submit jeep for verification"):
                act(core.register_vehicle, db, user["id"], plate, route_id, direction, jeep_type, message="Jeep submitted for verification.")
    owned = core.vehicles(db, user["id"])
    if not owned:
        st.info("Register your jeep to get started.")
    for vehicle in owned:
        route = ROUTES[vehicle["route_id"]]
        with st.container(border=True):
            st.subheader(vehicle["plate"])
            st.caption(f"{route['label']} · {vehicle['jeep_type']}")
            if not vehicle["verified"]:
                st.warning("Waiting for reviewer verification.")
                continue
            with st.form(f"update-{vehicle['id']}"):
                direction = st.selectbox("Current trip starts at", [route["a"], route["b"]], index=0 if vehicle["from_stop"] == route["a"] else 1, format_func=place_name)
                full = st.checkbox("Full na — no seats available", value=bool(vehicle["full"]))
                last = st.checkbox("Huling sakay — my last trip before going home", value=bool(vehicle["last_trip"]))
                ended = st.checkbox("Off duty / trip ended", value=bool(vehicle["ended"]))
                seats = st.number_input("Seats available", min_value=0, max_value=30, value=int(vehicle["seats"]))
                eta = st.number_input("Arrival at this direction's boarding point (minutes)", min_value=1, max_value=120, value=int(vehicle["eta"]))
                st.caption("Full forces seats to zero. A last trip remains available until full or ended. Availability expires after 30 minutes; send another update to renew it.")
                if st.form_submit_button("Save jeep status", type="primary"):
                    act(core.update_vehicle, db, user["id"], vehicle["id"], full=full, last_trip=last, ended=ended, seats=int(seats), eta=int(eta), from_stop=direction, message="Your passengers can now see this status.")


def fares_page(db, user):
    st.title("Fares & verification")
    st.caption(f"Initial sources checked {CHECKED_ON}. New driver proposals never affect estimates before approval.")
    cols = st.columns(2)
    for column, (mode, rule) in zip(cols, core.fare_rules(db).items()):
        with column, st.container(border=True):
            st.subheader(f"{mode.title()} jeep")
            st.metric("First 4 kilometres", money(rule["base"]))
            st.write(f"+{money(rule['per_km'])} per succeeding kilometre")
            st.caption(f"Effective {rule['effective']} · {'Published source' if rule['submitted_by'] is None else 'Human reviewed'}")
            st.link_button("Supporting government source", rule["source"])
    st.link_button("Official LRT-2 fare matrices", RAIL_SOURCE)
    if user and user["role"] in ("driver", "reviewer"):
        with st.expander("Submit a fare update"):
            with st.form("propose_fare"):
                mode = st.selectbox("Jeep type", ["traditional", "modern"])
                base = st.number_input("First 4 km (₱)", min_value=1.0, max_value=100.0, value=14.0, step=0.25)
                per_km = st.number_input("Each succeeding km (₱)", min_value=0.0, max_value=20.0, value=2.0, step=0.05)
                effective = st.date_input("Effective date", value=date.today())
                source = st.text_input("Official HTTPS government source URL")
                note = st.text_area("What changed? Include the order or fare matrix details.", max_chars=500)
                if st.form_submit_button("Send for review", type="primary"):
                    act(core.submit_fare, db, user["id"], mode, base, per_km, effective.isoformat(), source, note, message="Fare update submitted. Current estimates are unchanged until approval.")
    else:
        st.info("Drivers can sign in to propose fare changes. Reviewers approve them after checking evidence.")
    if user and user["role"] == "reviewer":
        st.subheader("Jeep verification queue")
        pending = db.execute("SELECT vehicles.*,users.username FROM vehicles JOIN users ON users.id=vehicles.owner_id WHERE verified=0").fetchall()
        if not pending:
            st.caption("No jeeps awaiting verification.")
        for vehicle in pending:
            with st.container(border=True):
                st.write(f"**{vehicle['plate']}** · {vehicle['username']} · {ROUTES[vehicle['route_id']]['label']}")
                st.caption("Verify the driver's identity, plate and authorised route outside the app before approving.")
                confirmed = st.checkbox("I have checked the driver, plate and route", key=f"verified-check-{vehicle['id']}")
                if st.button("Verify jeep", key=f"verify-{vehicle['id']}", disabled=not confirmed):
                    act(core.verify_vehicle, db, user["id"], vehicle["id"], message="Jeep verified. The driver can now publish availability.")
    proposals = core.fare_proposals(db)
    if user:
        st.subheader("Fare submissions")
        visible = proposals if user["role"] == "reviewer" else [p for p in proposals if p["submitted_by"] == user["id"]]
        if not visible:
            st.caption("No submissions to show.")
        for proposal in visible:
            with st.container(border=True):
                st.write(f"**{proposal['mode'].title()} · {money(proposal['base'])} + {money(proposal['per_km'])}/km**")
                st.caption(f"{proposal['state'].upper()} · effective {proposal['effective']} · by {proposal['username']}")
                st.write(proposal["note"])
                st.link_button("Open source to verify", proposal["source"])
                if proposal["state"] == "pending" and user["role"] == "reviewer":
                    if proposal["submitted_by"] == user["id"]:
                        st.info("Your own proposal needs a second reviewer.")
                        continue
                    with st.form(f"review-{proposal['id']}"):
                        note = st.text_area("Verification findings (check rate, coverage and date)", max_chars=500)
                        approve, reject = st.columns(2)
                        yes = approve.form_submit_button("Approve", type="primary")
                        no = reject.form_submit_button("Reject")
                        if yes or no:
                            act(core.review_fare, db, user["id"], proposal["id"], yes, note, message="Review recorded. Approved rates become active on their effective date.")
                elif proposal["review_note"]:
                    st.caption(f"Review: {proposal['review_note']}")


@st.fragment(run_every="30s")
def render_page():
    db = core.connect()
    try:
        user = current_user(db)
        page = st.session_state.page
        if page == "Plan a ride":
            plan_page(db)
        elif page == "Road alerts":
            alerts_page(db, user)
        elif page == "Discover places":
            discover_page()
        elif page == "Driver hub":
            driver_page(db, user)
        else:
            fares_page(db, user)
    except (ValueError, sqlite3.Error) as exc:
        st.error(f"Could not load this page: {exc}")
    finally:
        db.close()


def main():
    st.set_page_config(page_title="Biyahero · commute planner", page_icon="🚌", layout="wide")
    st.session_state.setdefault("page", "Plan a ride")
    st.session_state.setdefault("trip_origin", "up")
    st.session_state.setdefault("trip_destination", "museum")
    apply_phone_style()
    db = core.connect()
    try:
        core.init_db(db)
        try:
            reviewer = st.secrets.get("demo_reviewer")
        except FileNotFoundError:
            reviewer = None  # Local use without a secrets file.
        if reviewer is not None:
            core.ensure_demo_reviewer(db, reviewer.get("username"), reviewer.get("password"))
    except (ValueError, sqlite3.Error) as exc:
        st.error(f"Could not initialize the app: {exc}")
        db.close()
        st.stop()
    with st.container(key="phone_shell"):
        with st.container(key="phone_header"):
            st.markdown('<div class="phone-status"><span>9:41</span><span>5G · ▰</span></div><div class="phone-brand">biyahero.<span>Metro Manila</span></div>', unsafe_allow_html=True)
        with st.container(key="phone_content"):
            try:
                account_panel(db)
            finally:
                db.close()
            if "flash" in st.session_state:
                st.success(st.session_state.pop("flash"))
            render_page()
        labels = {"Plan a ride": "🚌 Ride", "Road alerts": "⚠ Alerts", "Discover places": "⌖ Explore", "Driver hub": "🚐 Driver", "Fares & review": "₱ Fares"}
        with st.container(key="mobile_nav"):
            st.segmented_control("Go to", PAGES, key="page", required=True, format_func=lambda p: labels[p], label_visibility="collapsed", width="stretch")



if __name__ == "__main__":
    main()
