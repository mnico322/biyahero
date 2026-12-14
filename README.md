# Biyahero — Python source code

A runnable commute-app prototype with Python application and database logic. A small browser script embedded in `mobile_ui.py` positions the hover popup; no separate TypeScript or JavaScript project is required. The web app opens inside a scrolling phone mockup with bottom navigation and mobile-sized controls.

## Hosted team demo

See [DEPLOY.md](DEPLOY.md) for the exact GitHub and Streamlit steps, reviewer setup, and a two-device smoke test. The hosted demo starts with an empty account database and seeded sample jeeps/fares. Never commit a database or secret. Cloud storage is temporary and this is not a production or GPS-backed service.

## Quick start

Use Python 3.12 (recommended for the pinned dependencies). Open a terminal in this folder:

```bash
python -m venv .venv
```

Activate the environment:

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Windows Command Prompt:

```bat
.venv\Scripts\activate.bat
```

Linux / macOS / WSL:

```bash
source .venv/bin/activate
```

Then install and run:

```bash
python -m pip install -r requirements.txt
python core.py create-admin
python -m streamlit run app.py
```

`create-admin` prompts for a reviewer password; no default password is bundled. Open the local URL printed by Streamlit, usually http://localhost:8501.

## Try the complete flow

1. Register a **driver** account using **Account & settings** at the top of the phone.
2. Open **Driver hub**, register a plate and choose a route/direction.
3. Sign out and sign in as **admin** using the reviewer password you created.
4. Open **Fares & review**, check the driver's identity, plate and route outside the app, then verify their jeep.
5. Sign back in as the driver. Set seats, arrival estimate, **Full na**, **Huling sakay**, and **Off duty / trip ended**.
6. Choose a start and destination and tap **Find my route**. The plate, route signboard, direction, capacity and last-trip signal appear in the instructions. Turn off sample jeeps to use only real driver-entered reports.
7. Submit a fare change as the driver. Check that passenger estimates stay unchanged while it is pending. Review it as admin; an approved fare starts applying on its effective date.
8. Report an accident in **Road alerts**. It appears on the incident map and adds a reported delay to affected trips. The reporter or reviewer can resolve it.
9. Open **Discover places** and click **Plan a ride here**.

Passengers can browse without signing in. Reporting requires an account. Drivers can update only their own verified jeep. Reviewer accounts are created only from the local command line. A reviewer cannot approve their own fare proposal; create a second reviewer with `python core.py create-admin --username reviewer_two` if needed.

## Files

- `app.py`: Streamlit screens, forms, map pins and navigation.
- `core.py`: SQLite storage, login, permissions, fare verification, reports and route calculations.
- `data.py`: places, sample route connections, fare references and tourism photos. Edit this to expand the network.
- `mobile_ui.py`: phone frame and responsive CSS, injected by Python.
- `route_map.py`: highlighted PyDeck paths and numbered stops.
- `route_shapes.json`: bundled, direction-specific road/walking demo geometries.
- `build_route_shapes.py`: optional one-time shape rebuild; the app does not call this during refresh.
- `tests.py`: standard-library tests for routes, permissions, verification, expiry and persistence.
- `requirements.txt`: Streamlit and PyDeck (their dependencies install automatically).
- `.streamlit/config.toml`: optional colour theme.

The app creates `sakay.db` alongside the source. It stores accounts, registered jeeps, status updates, incidents and fare proposals. Reopening the app preserves those records. Back up the database while the app is stopped. An optional `SAKAY_DB` environment variable selects another file path; its parent directory must exist.

## What is real and what is a prototype

Initial jeep fares use the published **28 September 2026** update: traditional ₱14 for 4 km plus ₱2 per succeeding km; modern ₱17 plus ₱2.40. Source checked **8 October 2026**:
https://www.pna.gov.ph/articles/1284951

The three included LRT-2 station-pair amounts use the LRTA's published 2026 discounted Beep matrix: Katipunan–Cubao ₱8, Katipunan–Recto ₱13, Cubao–Recto ₱11.50:
https://www.lrta.gov.ph/tickets-and-fares/

The app does **not** scrape fares automatically. Drivers provide a government source link, and a reviewer checks the document before approving it. Approval is an app review record, not government certification. Estimates use approximate distances and a conservative whole-kilometre calculation; an official route-specific fare matrix can differ. The 20% option applies only to jeep legs.

Routes, boarding points, distances, walking times and train waits are illustrative. Confirm real routes and stops with operators before using the app for travel. Sample plates start with **DEMO** and are labelled in passenger results; disable samples to exclude them. Actual driver ETAs are manually entered, not GPS-tracked.

A jeep's availability is specific to the route direction the driver selects. **Huling sakay** means the driver's final trip before going home. The last trip remains boardable while seats remain; the app does not invent a future return trip. Full, ended, zero-seat and stale (over 30 minutes) actual jeep updates are excluded from arrival estimates. When a jeep leg has no available update, the trip's arrival is shown as unknown.

Community incidents are unverified, expire after three hours and contribute delay only once per affected route, even if a transfer touches the same location twice. Estimates are refreshed every 30 seconds while the app is open. After you tap **Find my route**, the selected ride is highlighted on the map: green jeep paths, purple rail connections and amber walking paths. Use **Highlight this route** to choose an alternative. Numbered pins show start, transfers and destination. Jeep/walking shapes come from road/pedestrian routing using OpenStreetMap, OSRM and FOSSGIS; they are demo routes, not verified operator/franchise paths. Purple rail lines are illustrative stop connections. If a saved road shape is missing or invalid, the app draws a clearly labelled dashed schematic line instead. For verified service paths, replace the coordinate arrays in `route_shapes.json` with operator-validated GeoJSON line coordinates (`[longitude, latitude]`). Maps and photos need internet access; SQLite and the core calculations run locally.

Photo credit and licence links appear alongside every tourism photo. The app is intended for local development and a class/project demonstration. Public operation needs real route datasets, operator onboarding, deployment with durable storage, and production account management.

## Check the code

```bash
python -m unittest -v tests.py
```

Tests cover all 56 distinct origin/destination pairs, full/off-duty/stale vehicle exclusion, directional last trips, discounts, role/ownership checks, pending/future/rejected fares, incident expiry/resolution and database persistence. The delivered screens were also exercised with Streamlit's AppTest, including driver status submission and reviewer approval.

## Phone layout and route-map update

Desktop browsers show a centred **390 × 844 px** phone frame, capped to the available viewport height. Only the middle content area scrolls; the mock status bar and bottom Ride/Alerts/Explore/Driver/Fares navigation stay visible inside the frame. Narrow browser windows shrink the same frame to fit. Account management is inside the phone instead of a separate desktop sidebar.

The old version used `st.map`, which draws points; it contained no path layer or street geometry. This version uses PyDeck `PathLayer` with visible 6-pixel lines and a white outline, plus numbered stops. Selecting another ride updates both the path and step instructions.

Road geometry is bundled, so route refreshes do not send requests to a public routing service. To rebuild shapes, optionally run `python build_route_shapes.py`. Successful existing shapes are reused; unavailable requests keep the existing shape or leave a dashed fallback. The rebuild respects the public service limit of one request per second. The app displays OpenStreetMap/OSRM/FOSSGIS attribution and a fix-the-map link. Source: https://routing.openstreetmap.de/about.html

Keep your existing `sakay.db` when replacing source files to retain accounts and approvals. Reinstall requirements, then restart Streamlit. The database schema is unchanged.

## Map-rendering fix

PyDeck string constants for pixel units and text alignment now use `pydeck.types.String`, so they serialize as fixed values rather than JavaScript expressions. The map container also reserves 320 pixels of height inside the scrolling phone frame. Replace `route_map.py`, `mobile_ui.py`, and `app.py` from this update and restart Streamlit. Your existing database can be retained.

## Jeep hover and tap details

Hover over a jeep icon to see **Plate number**, **Passengers who can still fit**, and **Last ride: Yes / No**. A full jeep shows zero spaces. **Yes — Huling sakay** means the driver's final trip before going home. Tap/click a jeep to keep those same details in a card directly below the map. Tap empty map space to deselect it. The card uses the latest marker data on refresh and disappears if the selected jeep is no longer on the chosen route. Positions remain clearly labelled samples; no live GPS feed is connected.

To apply this behavior, replace `app.py` and `route_map.py` and restart Streamlit. If you renamed the brand locally to Biyahero, retain those edits when replacing `app.py`. Your database and phone styling need no change. Tests and this README are also updated.

## Standard phone size and on-route sample jeeps

The header, scrolling content and footer are separate containers. The footer stays in normal layout inside the frame, so it does not disappear when scrolling or switching pages. All five navigation buttons fit in one row. On smaller windows the frame shrinks to the viewport instead of extending below it.

The initial map shows the area without jeep icons or route paths. Tap **Find my route** to highlight your selected journey and show sample jeeps positioned along its saved jeep road geometry. Changing stops, discount, jeep type or sample preference requires another request; choosing an alternative changes its highlighted path and matching jeeps. The full sample jeep is visible with its status but is excluded from boarding/arrival estimates. Marker tooltips show the demo plate, signboard, seats and last-trip status. Rail and walking legs have no jeep icons.

These positions are illustrative, not GPS. Real registered drivers have no location feed, so the app does not invent map positions for them. Turn off **Include clearly labelled sample jeeps** to hide all simulated markers and use verified driver reports for boarding estimates. No database migration is needed. Replace the source files, keep your existing `sakay.db`, install the pinned requirements and restart Streamlit.

## Above-cursor tooltip, UP–Katipunan boarding and fares

Jeep details now float 12 pixels above the cursor, outside the small map's clipping container. The popup is kept within the phone width and disappears when the pointer leaves the map or the page scrolls. Plate, remaining capacity and the last-ride flag remain visible; tapping still opens the existing details card. A small embedded browser script in `mobile_ui.py` positions this overlay; application and database logic remain Python.

The UP–Katipunan jeep now starts at **Shuster Gate, on the Katipunan side**, instead of drawing a jeep through campus from University Avenue. Choosing UP University Avenue adds a separate, free walking leg to the gate. The saved road path starts at the gate-side stop. Coordinates are OpenStreetMap routing demos, not an operator-verified service route. The gate-side point is approximate; confirm the actual boarding spot with the driver.

A regular traditional UP–Katipunan trip totals **₱14** with the bundled verified fare rules. The walking segment is free. Discounted jeep fares are explicitly labelled when the 20% toggle is on, and options show their transport modes and a fare breakdown. The initial ₱11.50 LRT-2 Cubao–Recto fare stays on its train leg. Fare directory and jeep estimates read the same approved database rules. Startup repairs an outdated/mismatched built-in seed for the same published effective date without overwriting reviewer-approved driver submissions. The existing `up-katipunan` direction name `up` is migrated to `shuster`, retaining vehicle ownership and status.

Replace `app.py`, `mobile_ui.py`, `core.py`, `data.py`, and `route_shapes.json` for this update, then restart Streamlit. Keep your `sakay.db` and local Biyahero branding changes. No manual schema migration is required. Tests and this README are also updated.

Route background: https://upd.edu.ph/wp-content/uploads/2022/09/Memo-LMTB-22-04-Traffic-Scheme-on-Campus-effect-5-Sept22.pdf describes the campus-entry variant exiting via Shuster; this prototype now represents the gate-side boarding service specified for the demo. It does not assume that every UP–Katipunan jeep has the same campus access.

## Common jeep loading and unloading areas

Route instructions now include **Where to board / get off** for each jeep leg. **Explore → Jeep loading areas** provides a directory, route/direction filters, source links and named-area map searches. The map's optional **B** and **U** markers identify boarding and unloading areas; tapping an area pin opens its guide. Places without a confirmed location reference have no precise pin. The directory currently contains 11 common area entries and covers both directions of the five demo jeep connections.

The guides distinguish:

- The UP-Katipunan terminal under the Aurora/Katipunan flyover from the LRT station entrance.
- Gate-side Shuster boarding from campus-entry route variants. The gate is not automatically a designated loading bay.
- The UP-Philcoa terminal behind the old Jollibee from the roadside PUV stops on Commonwealth.
- General Romulo/Araneta jeep queues from Cubao-Arayat/P.A. Bernardo and provincial bus terminals.
- Quiapo/Pier/Anda and Taft/Finance Road access areas from the doorways of Manila Cathedral and Fine Arts.

Each entry includes its source, a source-quality label, a check date of **14 October 2026**, a landmark and a curb/direction note. University directions and Araneta City's transport listing are used where available; venue guides, transit listings and labelled community reports fill specific gaps. These are common-area guides, not an official live stop registry. Current curb restrictions, campus access and cutting trips must be confirmed locally. The existing routing shapes are still road-based demonstrations. Additional station-to-loading-area and destination-access walks shown in these notes are not included in the demo's estimated trip time.

Two real photographs are bundled locally so they do not depend on third-party image servers at runtime: a Philcoa roadside PUV stop (3 May 2026, P1898, CC BY 4.0) and the Aurora/Katipunan flyover area (24 March 2025, RFNirmala, CC0). The flyover photo is a landmark reference, not a close-up of the queue. Locations without a suitable checked photograph have no image placeholder. The app displays author, date, source and licence; `assets/loading_areas/CREDITS.md` records provenance and modifications. No AI-generated location image is used.

For this feature replace `app.py`, `route_map.py`, and `mobile_ui.py`; add `loading_areas.py`, `loading_ui.py`, and the complete `assets/loading_areas` folder. Restart Streamlit. Keep your database and local Biyahero name edits. No database migration is required.

To extend the directory, edit `AREAS` and the explicitly directional `GUIDES` in `loading_areas.py`. Include a source and date, do not infer return-direction curbs automatically, and leave `position=None` or `photo=None` when a precise location or suitable image cannot be established.
