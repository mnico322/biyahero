"""Mobile stop cards and directory, using only the curated source-backed data."""
import streamlit as st
import pydeck as pdk
from pydeck.types import String
from data import PLACES, ROUTES
from loading_areas import AREAS, GUIDES, PHOTOS, CHECKED_ON, guide_for_leg, map_search, photo_path


def render_area(area_id, role=None, show_photos=True):
    area = AREAS[area_id]
    heading = {"board": "Board here", "unload": "Get off here", "nearby": "Nearby common area"}.get(role, "Common area")
    st.markdown(f"**{heading} · {area['name']}**")
    st.write(area["landmark"])
    st.write(area["instruction"])
    st.caption(area["evidence"] + f" · source checked {CHECKED_ON}")
    st.caption(area["pin_note"])
    st.markdown(f"[Directions source]({area['source']}) · [Open area in Maps]({map_search(area)})")
    for index, source in enumerate(area["extra_sources"], 1):
        st.markdown(f"[Additional source {index}]({source})")
    path = photo_path(area)
    if show_photos and path:
        photo = PHOTOS[area["photo"]]
        st.image(str(path), width="stretch", caption=photo["caption"])
        st.caption(f"Photograph: {photo['author']} · {photo['date']} · {photo['licence']}")
        st.caption("Resized for display; no crops or AI editing.")
        st.markdown(f"[Original photo]({photo['source']}) · [Photo licence]({photo['licence_url']})")


def render_leg_guide(leg):
    guide = guide_for_leg(leg)
    if not guide:
        return
    with st.expander("Where to board / get off"):
        st.caption(guide["note"])
        render_area(guide["board"], "board")
        st.divider()
        render_area(guide["unload"], "unload")
        if guide["nearby"]:
            with st.expander("Other common areas along this corridor"):
                for area_id in guide["nearby"]:
                    render_area(area_id, "nearby")
                    st.divider()


def directory_page():
    st.subheader("Common jeep loading & unloading areas")
    st.caption("Choose the route and direction. Pins identify areas, not surveyed bays; follow current curb signs and confirm the jeep's signboard.")
    route_id = st.selectbox("Jeep route", ["all", *ROUTES], format_func=lambda r: "All routes" if r == "all" else ROUTES[r]["label"], key="areas_route")
    area_ids = list(AREAS)
    if route_id != "all":
        route = ROUTES[route_id]
        start = st.selectbox("Travelling from", [route["a"], route["b"]], format_func=lambda s: PLACES[s]["name"], key=f"areas_direction_{route_id}")
        guide = GUIDES[(route_id, start)]
        area_ids = list(dict.fromkeys([guide["board"], guide["unload"], *guide["nearby"]]))
        st.info(guide["note"])
    show_photos = st.toggle("Show real location photos", value=True, key="areas_photos")
    points = [{"position": AREAS[i]["position"], "name": AREAS[i]["name"], "tooltip_text": AREAS[i]["name"] + "\n" + AREAS[i]["pin_note"]} for i in area_ids if AREAS[i]["position"] is not None]
    if points:
        from route_map import fit_view
        pins = [{"position": p["position"]} for p in points]
        layer = pdk.Layer("ScatterplotLayer", id="directory-areas", data=points, get_position="position", get_radius=9, radius_units=String("pixels"), get_fill_color=[20, 117, 176], stroked=True, get_line_color=[255, 255, 255], line_width_min_pixels=2, pickable=True)
        deck = pdk.Deck(layers=[layer], initial_view_state=fit_view([], pins), map_provider="carto", map_style="light", tooltip={"text": "{tooltip_text}"})
        with st.container(key="loading_directory_map"):
            st.pydeck_chart(deck, height=240, key="loading_directory", alt="Approximate common jeep loading and unloading areas; source details below")
        st.caption("Only areas with a usable location reference are pinned. Other entries have a named-area Maps link instead of a guessed curb pin.")
    for area_id in area_ids:
        with st.expander(AREAS[area_id]["name"]):
            render_area(area_id, show_photos=show_photos)
