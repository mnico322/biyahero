"""Run: python -m unittest -v tests.py"""
import tempfile
import time
import unittest
from pathlib import Path
from datetime import date, timedelta
import core
from data import PLACES, FARE_SOURCE


class CommuteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = core.connect(Path(self.temp.name) / 'test.db')
        core.init_db(self.db)
        self.driver = core.create_user(self.db, 'driver_one', 'test-password-123', 'driver')
        self.other = core.create_user(self.db, 'driver_two', 'test-password-123', 'driver')
        self.rider = core.create_user(self.db, 'passenger', 'test-password-123')
        self.admin = core.create_user(self.db, 'reviewer', 'test-password-123', 'reviewer', allow_reviewer=True)

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def test_login_and_role_permissions(self):
        self.assertEqual(core.authenticate(self.db, 'DRIVER_ONE', 'test-password-123')['id'], self.driver)
        with self.assertRaises(ValueError):
            core.authenticate(self.db, 'driver_one', 'wrong-password')
        with self.assertRaises(PermissionError):
            core.create_user(self.db, 'fakeadmin', 'test-password-123', 'reviewer')
        with self.assertRaises(PermissionError):
            core.register_vehicle(self.db, self.rider, 'ABC 1234', 'up-katipunan', 'shuster', 'traditional')

    def test_direction_full_last_ended_and_stale(self):
        vehicle = core.register_vehicle(self.db, self.driver, 'ABC 1234', 'up-katipunan', 'shuster', 'traditional')
        args = dict(full=False, last_trip=True, ended=False, seats=4, eta=2)
        with self.assertRaises(PermissionError):
            core.update_vehicle(self.db, self.driver, vehicle, **args)
        core.verify_vehicle(self.db, self.admin, vehicle)
        core.update_vehicle(self.db, self.driver, vehicle, **args)
        with self.assertRaises(PermissionError):
            core.update_vehicle(self.db, self.other, vehicle, **args)
        trips = core.plan_trips(self.db, 'shuster', 'katipunan', include_samples=False)
        direct = next(t for t in trips if len(t['legs']) == 1)
        self.assertTrue(direct['available'])
        self.assertTrue(direct['legs'][0]['vehicle']['last_trip'])
        reverse = next(t for t in core.plan_trips(self.db, 'katipunan', 'shuster', include_samples=False) if len(t['legs']) == 1)
        self.assertFalse(reverse['available'])
        self.assertIsNone(reverse['minutes'])
        for flag in ('full', 'ended'):
            core.update_vehicle(self.db, self.driver, vehicle, **{**args, flag: True})
            self.assertFalse(next(t for t in core.plan_trips(self.db, 'shuster', 'katipunan', include_samples=False) if len(t['legs']) == 1)['available'])
        core.update_vehicle(self.db, self.driver, vehicle, **args)
        self.db.execute('UPDATE vehicles SET updated_at=? WHERE id=?', (time.time() - 1801, vehicle))
        self.db.commit()
        self.assertFalse(next(t for t in core.plan_trips(self.db, 'shuster', 'katipunan', include_samples=False) if len(t['legs']) == 1)['available'])

    def test_fare_review_and_effective_dates(self):
        original = core.fare_rules(self.db)['traditional']['base']
        proposal = core.submit_fare(self.db, self.driver, 'traditional', 18, 3, date.today().isoformat(), FARE_SOURCE, 'An updated fare matrix')
        self.assertEqual(core.fare_rules(self.db)['traditional']['base'], original)
        with self.assertRaises(PermissionError):
            core.review_fare(self.db, self.driver, proposal, True, 'Source and rate checked')
        core.review_fare(self.db, self.admin, proposal, True, 'Source and rate checked')
        self.assertEqual(core.fare_rules(self.db)['traditional']['base'], 18)
        with self.assertRaises(ValueError):
            core.review_fare(self.db, self.admin, proposal, True, 'Source and rate checked')
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        future = core.submit_fare(self.db, self.driver, 'traditional', 20, 3, tomorrow, FARE_SOURCE, 'A future dated update')
        core.review_fare(self.db, self.admin, future, True, 'Future effective date checked')
        self.assertEqual(core.fare_rules(self.db)['traditional']['base'], 18)
        self.assertEqual(core.fare_rules(self.db, tomorrow)['traditional']['base'], 20)
        bad = core.submit_fare(self.db, self.driver, 'traditional', 19, 3, date.today().isoformat(), FARE_SOURCE, 'A rejected rate proposal')
        core.review_fare(self.db, self.admin, bad, False, 'Evidence does not match')
        self.assertEqual(core.fare_rules(self.db)['traditional']['base'], 18)
        own = core.submit_fare(self.db, self.admin, 'traditional', 18, 3, date.today().isoformat(), FARE_SOURCE, 'My own proposed rates')
        with self.assertRaises(PermissionError):
            core.review_fare(self.db, self.admin, own, True, 'I approve my own rates')
        self.assertFalse(core.official_source('https://gov.ph.evil.com/matrix'))
        self.assertFalse(core.official_source('http://www.pna.gov.ph/matrix'))

    def test_reports_resolve_expire_and_affect_delay(self):
        before = core.plan_trips(self.db, 'shuster', 'katipunan')[0]['minutes']
        report = core.submit_incident(self.db, self.rider, 'katipunan', 'Accident', 'A road accident near the station', 10)
        self.assertEqual(core.plan_trips(self.db, 'shuster', 'katipunan')[0]['minutes'], before + 10)
        with self.assertRaises(PermissionError):
            core.resolve_incident(self.db, self.other, report)
        core.resolve_incident(self.db, self.rider, report)
        self.assertEqual(core.plan_trips(self.db, 'shuster', 'katipunan')[0]['minutes'], before)
        expired = core.submit_incident(self.db, self.rider, 'katipunan', 'Accident', 'Another road accident', 10)
        self.db.execute('UPDATE incidents SET created_at=? WHERE id=?', (time.time() - 10801, expired))
        self.db.commit()
        self.assertEqual(core.incidents(self.db), [])

    def test_up_katipunan_regular_fare_and_legacy_seed_correction(self):
        self.db.execute("UPDATE fares SET base=11.5 WHERE mode='traditional' AND submitted_by IS NULL")
        self.db.execute("UPDATE vehicles SET from_stop='up' WHERE route_id='up-katipunan' AND from_stop='shuster'")
        self.db.commit()
        core.init_db(self.db)
        trip = next(t for t in core.plan_trips(self.db, 'up', 'katipunan') if [l['mode'] for l in t['legs']] == ['walk', 'jeep'])
        self.assertEqual(trip['fare'], 14)
        self.assertEqual(trip['legs'][0]['fare'], 0)
        self.assertEqual(trip['legs'][1]['fare'], core.fare_rules(self.db)['traditional']['base'])
        self.assertEqual(trip['legs'][1]['a'], 'shuster')
        self.assertEqual(trip['legs'][1]['vehicle']['from_stop'], 'shuster')
        import route_map
        lines, _, warnings = route_map.map_data(trip)
        self.assertFalse(warnings)
        self.assertEqual(lines[-1]['color'], route_map.COLORS['jeep'])
        self.assertLess(abs(lines[-1]['path'][0][0] - PLACES['shuster']['lon']), .001)

    def test_network_discounts_persistence_and_seed_idempotence(self):
        for a in PLACES:
            for b in PLACES:
                if a != b:
                    self.assertTrue(core.plan_trips(self.db, a, b), f'{a} -> {b}')
        normal = core.plan_trips(self.db, 'shuster', 'katipunan')[0]['fare']
        discounted = core.plan_trips(self.db, 'shuster', 'katipunan', discount=True)[0]['fare']
        self.assertEqual(discounted, round(normal * .8, 2))
        count = self.db.execute('SELECT count(*) FROM vehicles').fetchone()[0]
        core.init_db(self.db)
        self.assertEqual(self.db.execute('SELECT count(*) FROM vehicles').fetchone()[0], count)
        self.assertEqual(core.plan_trips(self.db, 'up', 'up'), [])
        self.assertEqual(core.estimate_jeep_fare(5, {'base': 14, 'per_km': 2}), 16)
        second = core.connect(Path(self.temp.name) / 'test.db')
        self.assertEqual(core.user_by_id(second, self.driver)['username'], 'driver_one')
        second.close()


class CloudBootstrapTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "cloud.db"
        self.db = core.connect(self.path)
        core.init_db(self.db)
        self.password = "a-unique-test-password-2026"

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def test_bootstrap_is_idempotent_and_authenticates(self):
        reviewer = core.ensure_demo_reviewer(self.db, "admin", self.password)
        other = core.connect(self.path)
        try:
            core.init_db(other)
            self.assertEqual(core.ensure_demo_reviewer(other, "admin", self.password), reviewer)
            self.assertEqual(core.authenticate(other, "admin", self.password)["role"], "reviewer")
            self.assertEqual(other.execute("SELECT COUNT(*) FROM users").fetchone()[0], 1)
        finally:
            other.close()

    def test_separate_connections_share_driver_status(self):
        reviewer = core.ensure_demo_reviewer(self.db, "admin", self.password)
        driver = core.create_user(self.db, "demo_driver", self.password, "driver")
        vehicle = core.register_vehicle(self.db, driver, "TEST 123", "up-katipunan", "shuster", "traditional")
        core.verify_vehicle(self.db, reviewer, vehicle)
        reader = core.connect(self.path)
        try:
            def direct():
                return next(t for t in core.plan_trips(reader, "shuster", "katipunan", include_samples=False) if len(t["legs"]) == 1)
            core.update_vehicle(self.db, driver, vehicle, full=False, last_trip=True, ended=False, seats=4, eta=2)
            self.assertTrue(direct()["available"])
            self.assertTrue(direct()["legs"][0]["vehicle"]["last_trip"])
            core.update_vehicle(self.db, driver, vehicle, full=True, last_trip=True, ended=False, seats=0, eta=2)
            self.assertFalse(direct()["available"])
        finally:
            reader.close()

    def test_bootstrap_rejects_non_reviewer_collision(self):
        core.create_user(self.db, "admin", self.password, "driver")
        with self.assertRaises(ValueError):
            core.ensure_demo_reviewer(self.db, "admin", self.password)
        self.assertEqual(core.authenticate(self.db, "admin", self.password)["role"], "driver")

    def test_bootstrap_rejects_missing_or_placeholder_password(self):
        for password in (None, "short", "REPLACE_WITH_A_LONG_UNIQUE_PASSWORD"):
            with self.assertRaises(ValueError):
                core.ensure_demo_reviewer(self.db, "admin", password)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM users").fetchone()[0], 0)


class RouteMapTests(unittest.TestCase):
    def test_visible_lines_colors_and_selected_geometry(self):
        import route_map
        leg = {"id": "up-katipunan", "a": "up", "b": "katipunan", "mode": "jeep", "label": "UP – Katipunan"}
        coordinates = [route_map.coordinate("up"), [121.071, 14.644], route_map.coordinate("katipunan")]
        shape = {route_map.route_key(leg): {"coordinates": coordinates}}
        lines, pins, warnings = route_map.map_data({"legs": [leg]}, shape)
        self.assertEqual(lines[0]["path"], coordinates)
        self.assertEqual(lines[0]["color"], route_map.COLORS["jeep"])
        self.assertEqual(len(pins), 2)
        self.assertEqual(warnings, [])
        deck, _ = route_map.route_deck({"legs": [leg]}, shape)
        import json
        payload = json.loads(deck.to_json())
        highlighted = next(layer for layer in payload["layers"] if layer["id"] == "selected-route")
        self.assertEqual(highlighted["@@type"], "PathLayer")
        self.assertGreaterEqual(highlighted["widthMinPixels"], 6)
        self.assertEqual(highlighted["data"][0]["path"], coordinates)
        self.assertEqual(highlighted["widthUnits"], "pixels")
        outline = next(layer for layer in payload["layers"] if layer["id"] == "route-outline")
        self.assertEqual(outline["widthUnits"], "pixels")
        stops = next(layer for layer in payload["layers"] if layer["id"] == "stops")
        self.assertEqual(stops["radiusUnits"], "pixels")
        labels = next(layer for layer in payload["layers"] if layer["id"] == "stop-numbers")
        self.assertEqual(labels["getTextAnchor"], "middle")
        self.assertEqual(labels["getAlignmentBaseline"], "center")
        reverse = {**leg, "a": "katipunan", "b": "up"}
        self.assertNotEqual(route_map.route_key(leg), route_map.route_key(reverse))
        fallback, _, messages = route_map.map_data({"legs": [reverse]}, {})
        self.assertEqual(len(fallback), 16)
        self.assertTrue(messages)
        self.assertNotEqual(route_map.COLORS["jeep"], route_map.COLORS["train"])
        self.assertNotEqual(route_map.COLORS["train"], route_map.COLORS["walk"])

    def test_sample_jeeps_match_selected_direction_and_never_fake_real_gps(self):
        import json
        import route_map
        with tempfile.TemporaryDirectory() as tmp:
            db = core.connect(Path(tmp) / "markers.db")
            core.init_db(db)
            trip = next(t for t in core.plan_trips(db, "shuster", "katipunan") if len(t["legs"]) == 1)
            fleet = core.vehicles(db)
            markers = route_map.sample_jeep_markers(trip, fleet)
            self.assertEqual({m["name"] for m in markers}, {"DEMO 010", "DEMO FULL"})
            self.assertTrue(any("Full" in m["tooltip_text"] for m in markers))
            self.assertEqual(route_map.sample_jeep_markers({"legs": []}, fleet), [])
            self.assertEqual(route_map.sample_jeep_markers(trip, fleet, include_samples=False), [])
            self.assertEqual(route_map.sample_jeep_markers(trip, fleet, shapes={}), [])
            real_only = [{**v, "is_sample": 0} for v in fleet]
            self.assertEqual(route_map.sample_jeep_markers(trip, real_only), [])
            deck, _ = route_map.route_deck(trip, vehicles=fleet)
            icon = next(l for l in json.loads(deck.to_json())["layers"] if l["id"] == "sample-jeeps")
            self.assertEqual(icon["getIcon"], "jeep")
            self.assertEqual(icon["sizeUnits"], "pixels")
            db.close()

    def test_jeep_popup_capacity_last_trip_and_stale_selection(self):
        import route_map
        with tempfile.TemporaryDirectory() as tmp:
            db = core.connect(Path(tmp) / 'popup.db')
            core.init_db(db)
            fleet = core.vehicles(db)
            last_trip = next(t for t in core.plan_trips(db, 'up', 'circle') if len(t['legs']) == 1)
            marker = route_map.sample_jeep_markers(last_trip, fleet)[0]
            self.assertIn('Plate number: ' + marker['plate'], marker['tooltip_text'])
            self.assertIn('Passengers who can still fit: 6', marker['tooltip_text'])
            self.assertIn('Last ride: Yes — Huling sakay', marker['tooltip_text'])
            event = {'selection': {'objects': {'sample-jeeps': [marker]}}}
            refreshed = {**marker, 'passengers_left': 2}
            self.assertEqual(route_map.selected_jeep_marker(event, [refreshed])['passengers_left'], 2)
            self.assertIsNone(route_map.selected_jeep_marker(event, []))
            self.assertIsNone(route_map.selected_jeep_marker({'selection': {'objects': {}}}, [marker]))
            normal_trip = next(t for t in core.plan_trips(db, 'shuster', 'katipunan') if len(t['legs']) == 1)
            normal = route_map.sample_jeep_markers(normal_trip, fleet)
            self.assertTrue(all('Last ride: No' in m['tooltip_text'] for m in normal))
            full = next(m for m in normal if m['plate'] == 'DEMO FULL')
            self.assertEqual(full['passengers_left'], 0)
            db.close()

    def test_invalid_geometry_falls_back_safely(self):
        import route_map
        self.assertFalse(route_map.valid_path([[999, 14], [121, 14]]))
        self.assertFalse(route_map.valid_path([[121, float("nan")], [121, 14]]))
        leg = {"id": "recto-museum", "a": "recto", "b": "museum", "mode": "jeep", "label": "Quiapo – Taft"}
        lines, _, warnings = route_map.map_data({"legs": [leg]}, {route_map.route_key(leg): {"coordinates": []}})
        self.assertTrue(lines)
        self.assertTrue(warnings)


class PlannerScreenTests(unittest.TestCase):
    def test_search_gate_change_destination_and_disable_sample_icons(self):
        import json
        import os
        from unittest.mock import patch
        from streamlit.testing.v1 import AppTest
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"SAKAY_DB": str(Path(tmp) / "ui.db")}):
            app = AppTest.from_file(str(Path(__file__).with_name("app.py"))).run()
            self.assertFalse(app.exception)
            def layers():
                return json.loads(app.get("deck_gl_json_chart")[0].proto.json)["layers"]
            self.assertFalse(any(l["data"] for l in layers()))
            app.button(key="find_route").click().run()
            self.assertFalse(app.exception)
            self.assertTrue(any(l["id"] == "sample-jeeps" for l in layers()))
            app.selectbox(key="destination").select("katipunan").run()
            self.assertFalse(any(l["data"] for l in layers()))
            app.button(key="find_route").click().run()
            self.assertIn("₱14.00", app.selectbox(key="selected_route").options[0])
            self.assertIn("Jeep", app.selectbox(key="selected_route").options[0])
            self.assertTrue(any(l["id"] == "sample-jeeps" for l in layers()))
            app.toggle[0].set_value(False).run()
            app.button(key="find_route").click().run()
            self.assertFalse(any(l["id"] == "sample-jeeps" for l in layers()))
            for page in ["Road alerts", "Discover places", "Driver hub", "Fares & review", "Plan a ride"]:
                app.segmented_control(key="page").set_value(page).run()
                self.assertFalse(app.exception)


class LoadingAreaTests(unittest.TestCase):
    def test_directional_guides_sources_and_no_invented_curbs(self):
        from data import ROUTES
        from loading_areas import AREAS, GUIDES, guide_for_leg, area_markers
        self.assertEqual(set(GUIDES), {(r['id'], stop) for r in ROUTES.values() for stop in (r['a'], r['b'])})
        for (route, start), guide in GUIDES.items():
            self.assertTrue(guide_for_leg({'id': route, 'a': start, 'mode': 'jeep'}))
            for area_id in [guide['board'], guide['unload'], *guide['nearby']]:
                area = AREAS[area_id]
                self.assertTrue(area['source'].startswith('https://'))
                self.assertTrue(area['instruction'] and area['pin_note'] and area['evidence'])
        self.assertIsNone(guide_for_leg({'id': 'up-katipunan', 'a': 'shuster', 'mode': 'train'}))
        self.assertEqual(area_markers({'legs': []}), [])
        no_pin = {'legs': [{'id': 'up-circle', 'a': 'up', 'mode': 'jeep'}]}
        self.assertEqual(area_markers(no_pin), [])
        self.assertNotEqual(GUIDES[('recto-museum', 'recto')]['board'], GUIDES[('recto-museum', 'museum')]['unload'])

    def test_area_pins_and_selection_only_for_current_jeep_route(self):
        import json
        import route_map
        from loading_areas import area_markers, selected_area_marker
        trip = {'legs': [{'id': 'up-katipunan', 'a': 'shuster', 'b': 'katipunan', 'mode': 'jeep', 'label': 'UP Shuster Gate – Katipunan'}]}
        markers = area_markers(trip)
        self.assertEqual({m['role'] for m in markers}, {'board', 'unload'})
        self.assertEqual({m['area_id'] for m in markers}, {'shuster_gate', 'katipunan_terminal'})
        deck, _ = route_map.route_deck(trip, show_areas=True)
        layer = next(l for l in json.loads(deck.to_json())['layers'] if l['id'] == 'loading-areas')
        self.assertEqual(layer['sizeUnits'], 'pixels')
        self.assertEqual(layer['getIcon'], '@@=role')
        event = {'selection': {'objects': {'loading-areas': [markers[0]]}}}
        self.assertEqual(selected_area_marker(event, markers)['area_id'], 'shuster_gate')
        self.assertIsNone(selected_area_marker(event, []))
        self.assertIsNone(selected_area_marker({'selection': {'objects': {'sample-jeeps': [{}]}}}, markers))
        hidden, _ = route_map.route_deck(trip, show_areas=False)
        self.assertNotIn('loading-areas', [l['id'] for l in json.loads(hidden.to_json())['layers']])

    def test_real_photo_assets_and_credits(self):
        from loading_areas import PHOTOS, AREAS, ASSET_ROOT, photo_path
        from PIL import Image
        self.assertEqual(len(PHOTOS), 2)
        for photo in PHOTOS.values():
            self.assertTrue(photo['author'] and photo['date'] and photo['licence'])
            self.assertIn('commons.wikimedia.org/wiki/File:', photo['source'])
            self.assertTrue(photo['licence_url'].startswith('https://creativecommons.org/'))
            with Image.open(ASSET_ROOT / photo['file']) as im:
                self.assertGreaterEqual(im.width, 600)
                im.verify()
        self.assertIsNotNone(photo_path(AREAS['katipunan_terminal']))
        self.assertIsNone(photo_path(AREAS['shuster_gate']))
        self.assertTrue((ASSET_ROOT / 'CREDITS.md').is_file())

    def test_directory_filter_and_photo_toggle(self):
        import os
        from unittest.mock import patch
        from streamlit.testing.v1 import AppTest
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {'SAKAY_DB': str(Path(tmp) / 'directory.db')}):
            app = AppTest.from_file(str(Path(__file__).with_name('app.py'))).run()
            app.segmented_control(key='page').set_value('Discover places').run()
            self.assertFalse(app.exception)
            self.assertIn('Jeep loading areas', [tab.label for tab in app.tabs])
            count = len(app.get('image'))
            app.toggle(key='areas_photos').set_value(False).run()
            self.assertFalse(app.exception)
            self.assertEqual(len(app.get('image')), count - 2)
            app.selectbox(key='areas_route').select('up-katipunan').run()
            self.assertFalse(app.exception)
            app.selectbox(key='areas_direction_up-katipunan').select('katipunan').run()
            self.assertFalse(app.exception)
            self.assertTrue(any('Campus-entry services may use Magsaysay' in e.value for e in app.info))


if __name__ == '__main__':
    unittest.main()
