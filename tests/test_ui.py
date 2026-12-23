from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from mysql.connector import Error
import database, planner
from tests.catalogue_fixture import catalogue, Connection

ROOT = Path(__file__).resolve().parents[1]
ROAD = {"distance_km": 40.03, "duration_minutes": 70, "coordinates": []}


def app():
    return AppTest.from_file(str(ROOT / "main.py"), default_timeout=40).run()


class AppFlowTests(TestCase):
    def test_home_loads_without_database_and_has_four_images(self):
        with patch.object(
            database.mysql.connector, "connect", side_effect=Error(errno=2003)
        ) as connect:
            a = app()
            self.assertFalse(a.exception)
            self.assertEqual(len(a.get("image")), 4)
            self.assertEqual([b.label for b in a.button], ["Plan my journey"])
            connect.assert_not_called()
            a.button[0].click().run()
            self.assertFalse(a.exception)
            self.assertIn("Couldn't connect", a.error[0].value)

    def test_full_flow_and_previous_result_clears(self):
        with (
            catalogue() as path,
            patch.object(
                database.mysql.connector,
                "connect",
                side_effect=lambda **kw: Connection(path, **kw),
            ),
            patch.object(planner, "get_driving_route", return_value=ROAD),
        ):
            a = app()
            a.button[0].click().run()
            self.assertFalse(a.exception)
            self.assertEqual(len(a.multiselect[0].options), 36)
            self.assertTrue(a.multiselect[1].disabled)
            a.text_input[0].set_value("Dehradun")
            a.multiselect[0].set_value(["Uttarakhand"]).run()
            a.multiselect[1].set_value(["Mussoorie, Uttarakhand"]).run()
            a.multiselect[0].set_value(["Uttarakhand", "Rajasthan"]).run()
            self.assertIn("Mussoorie, Uttarakhand", a.multiselect[1].value)
            self.assertIn("Jaipur, Rajasthan", a.multiselect[1].options)
            a.checkbox[0].set_value(True)
            a.number_input[2].set_value(500)
            next(b for b in a.button if b.label == "Plan my journey").click().run()
            self.assertFalse(a.exception)
            self.assertIn("Increase your budget by", a.error[0].value)
            self.assertIn("to at least", a.error[0].value)
            self.assertEqual(a.metric[1].label, "Additional budget needed")
            result = a.session_state.journey
            self.assertTrue(result["return_home"])
            self.assertEqual(result["locations"][0], result["locations"][-1])
            self.assertEqual(len(result["schedule"]["days"]), 3)
            a.number_input[2].set_value(20000)
            next(b for b in a.button if b.label == "Plan my journey").click().run()
            self.assertFalse(a.exception)
            self.assertFalse(a.error)
            self.assertIn("within budget", a.success[0].value)
            self.assertEqual(len(a.metric), 4)
            # Change the destinations to invalidate the previous plan.
            a.multiselect[0].set_value(["Rajasthan"]).run()
            self.assertEqual(a.multiselect[1].value, [])
            self.assertFalse(a.metric)

    def test_interest_changes_rishikesh_daywise_itinerary(self):
        with (
            catalogue() as path,
            patch.object(
                database.mysql.connector,
                "connect",
                side_effect=lambda **kw: Connection(path, **kw),
            ),
            patch.object(planner, "get_driving_route", return_value=ROAD),
        ):
            a = app()
            a.button[0].click().run()
            a.text_input[0].set_value("Dehradun")
            a.multiselect[0].set_value(["Uttarakhand"]).run()
            a.multiselect[1].set_value(["Rishikesh, Uttarakhand"]).run()
            a.number_input[1].set_value(2)
            a.number_input[2].set_value(15000)
            a.checkbox[0].set_value(True)
            a.multiselect[2].set_value(["Adventure"])
            next(b for b in a.button if b.label == "Plan my journey").click().run()
            self.assertFalse(a.exception)
            self.assertTrue(any("Ganga river rafting" in v.value for v in a.markdown))
            a.multiselect[2].set_value(["Spirituality"])
            next(b for b in a.button if b.label == "Plan my journey").click().run()
            self.assertFalse(a.exception)
            self.assertTrue(any("Triveni Ghat" in v.value for v in a.markdown))
            self.assertFalse(any("Ganga river rafting" in v.value for v in a.markdown))
            a.multiselect[2].set_value(["History"])
            next(b for b in a.button if b.label == "Plan my journey").click().run()
            self.assertTrue(
                any(
                    "No matching scheduled visits for History" in x.value
                    for x in a.info
                )
            )

    def test_impossible_and_provider_failures(self):
        with (
            catalogue() as path,
            patch.object(
                database.mysql.connector,
                "connect",
                side_effect=lambda **kw: Connection(path, **kw),
            ),
        ):
            with patch.object(
                planner,
                "get_driving_route",
                return_value={
                    "distance_km": 200,
                    "duration_minutes": 540,
                    "coordinates": [],
                },
            ):
                a = app()
                a.button[0].click().run()
                a.text_input[0].set_value("Dehradun")
                a.multiselect[0].set_value(["Uttarakhand"]).run()
                a.multiselect[1].set_value(
                    ["Mussoorie, Uttarakhand", "Rishikesh, Uttarakhand"]
                )
                a.number_input[1].set_value(1)
                next(b for b in a.button if b.label == "Plan my journey").click().run()
                self.assertFalse(a.exception)
                self.assertTrue(any("No itinerary fits" in w.value for w in a.warning))
                self.assertFalse(a.metric)
            with patch.object(
                planner,
                "get_driving_route",
                side_effect=RuntimeError("provider unavailable"),
            ):
                a = app()
                a.button[0].click().run()
                a.text_input[0].set_value("Dehradun")
                a.multiselect[0].set_value(["Uttarakhand"]).run()
                a.multiselect[1].set_value(["Mussoorie, Uttarakhand"])
                next(b for b in a.button if b.label == "Plan my journey").click().run()
                self.assertFalse(a.exception)
                self.assertTrue(
                    any(
                        "Road routing is temporarily unavailable" in w.value
                        for w in a.warning
                    )
                )
                self.assertTrue(a.metric)
            with patch.object(planner, "get_driving_route", return_value=None):
                a = app()
                a.button[0].click().run()
                a.text_input[0].set_value("Dehradun")
                a.multiselect[0].set_value(["Uttarakhand"]).run()
                a.multiselect[1].set_value(["Mussoorie, Uttarakhand"])
                next(b for b in a.button if b.label == "Plan my journey").click().run()
                self.assertFalse(a.exception)
                self.assertTrue(
                    any("No supported travel connection" in w.value for w in a.warning)
                )

    def test_deployment_demo_works_without_geocoding_or_road_network(self):
        import os
        import location_service
        import route_service

        location_service.find_location.clear()
        route_service.get_driving_route.clear()
        with (
            catalogue() as path,
            patch.object(
                database.mysql.connector,
                "connect",
                side_effect=lambda **kw: Connection(path, **kw),
            ),
            patch.dict(os.environ, {"ROAM_OFFLINE_DEMO": "true"}),
            patch.object(
                route_service.requests,
                "get",
                side_effect=AssertionError("unexpected live API call"),
            ) as req,
        ):
            a = app()
            a.button[0].click().run()
            self.assertTrue(any("Demo mode" in x.value for x in a.info))
            a.text_input[0].set_value("Dehradun")
            a.multiselect[0].set_value(["Rajasthan"]).run()
            a.multiselect[1].set_value(["Jaipur, Rajasthan"])
            next(b for b in a.button if b.label == "Plan my journey").click().run()
            self.assertFalse(a.exception)
            self.assertEqual(len(a.metric), 4)
            req.assert_not_called()
        location_service.find_location.clear()
        route_service.get_driving_route.clear()
