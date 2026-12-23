from unittest import TestCase
from unittest.mock import patch
import planner
import math

PLACES = [
    {
        "id": 1,
        "name": "Dehradun",
        "state": "Uttarakhand",
        "latitude": 30.3165,
        "longitude": 78.0322,
    },
    {
        "id": 2,
        "name": "Mussoorie",
        "state": "Uttarakhand",
        "latitude": 30.4598,
        "longitude": 78.0644,
    },
    {
        "id": 3,
        "name": "Rishikesh",
        "state": "Uttarakhand",
        "latitude": 30.0869,
        "longitude": 78.2676,
    },
    {
        "id": 4,
        "name": "Lucknow",
        "state": "Uttar Pradesh",
        "latitude": 26.85,
        "longitude": 80.95,
    },
    {
        "id": 5,
        "name": "Sri Vijaya Puram",
        "state": "Andaman and Nicobar Islands",
        "latitude": 11.62,
        "longitude": 92.73,
    },
    {
        "id": 6,
        "name": "Kolkata",
        "state": "West Bengal",
        "latitude": 22.57,
        "longitude": 88.36,
    },
    {
        "id": 7,
        "name": "Chennai",
        "state": "Tamil Nadu",
        "latitude": 13.08,
        "longitude": 80.27,
    },
    {
        "id": 8,
        "name": "Kavaratti",
        "state": "Lakshadweep",
        "latitude": 10.57,
        "longitude": 72.64,
    },
    {
        "id": 9,
        "name": "New Delhi",
        "state": "Delhi",
        "latitude": 28.61,
        "longitude": 77.21,
    },
]
ACCESS = {
    i: {
        "road_region": "andaman" if i == 5 else "lakshadweep" if i == 8 else "mainland",
        "airport_access": i in (1, 4, 5, 6, 7, 9),
        "rail_access": i in (1, 3, 4, 6, 7, 9),
    }
    for i in range(1, 10)
}
ATTRACTIONS = [
    {
        "name": name,
        "city": p["name"],
        "state": p["state"],
        "category": category,
        "entry_fee": 0,
        "visit_time": 2,
    }
    for p, name, category in [
        (PLACES[1], "Kempty Falls", "nature"),
        (PLACES[2], "Triveni Ghat", "spiritual"),
        (PLACES[4], "Cellular Jail", "history"),
        (PLACES[7], "Lagoon", "nature"),
        (PLACES[8], "India Gate", "sightseeing"),
    ]
]
ROAD = {"distance_km": 40, "duration_minutes": 90, "coordinates": []}


class PlannerEdgeTests(TestCase):
    def plan(
        self,
        origin="Dehradun",
        destinations=("Mussoorie, Uttarakhand",),
        travellers=2,
        days=3,
        budget=20000,
        shared=True,
        interests=(),
        roundtrip=False,
    ):
        return planner.plan_trip(
            origin,
            list(destinations),
            travellers,
            days,
            budget,
            shared,
            list(interests),
            return_home=roundtrip,
        )

    def setUp(self):
        for attr, data in (
            ("list_destinations", PLACES),
            ("list_transport_access", ACCESS),
            ("list_attractions", ATTRACTIONS),
            ("get_driving_route", ROAD),
        ):
            p = patch.object(planner, attr, return_value=data)
            p.start()
            self.addCleanup(p.stop)

    def test_invalid_inputs_fail_before_services(self):
        with patch.object(planner, "list_destinations") as lookup:
            for changes in (
                {"origin": ""},
                {"destinations": []},
                {"travellers": 0},
                {"travellers": 21},
                {"travellers": True},
                {"days": 0},
                {"days": 31},
                {"days": 1.5},
                {"budget": 0},
                {"budget": float("nan")},
                {"budget": float("inf")},
                {"shared_room": "yes"},
                {"interests": ["not a category"]},
                {"return_home": "yes"},
                {"destinations": [str(i) for i in range(7)]},
            ):
                args = {
                    "origin": "Dehradun",
                    "destinations": ["Mussoorie"],
                    "travellers": 2,
                    "days": 3,
                    "budget": 20000,
                    "shared_room": True,
                    "interests": [],
                    "return_home": False,
                }
                args.update(changes)
                with (
                    self.subTest(changes=changes),
                    self.assertRaises(planner.PlanningError),
                ):
                    planner.plan_trip(**args)
            lookup.assert_not_called()

    def test_duplicate_destinations_and_origin(self):
        p = self.plan(
            destinations=[
                "Dehradun",
                "Mussoorie, Uttarakhand",
                "mussoorie,  uttarakhand",
            ]
        )
        self.assertEqual(len(p["legs"]), 1)
        with self.assertRaisesRegex(
            planner.PlanningError, "different from the starting"
        ):
            self.plan(destinations=["Dehradun"])

    def test_unknown_destination_and_empty_attractions(self):
        with patch.object(
            planner,
            "find_location",
            return_value={"name": "Unknown, India", "latitude": 20, "longitude": 75},
        ):
            with self.assertRaisesRegex(planner.PlanningError, "curated"):
                self.plan(destinations=["Unknown"])
        with patch.object(planner, "list_attractions", return_value=[]):
            with self.assertRaisesRegex(planner.PlanningError, "catalogue"):
                self.plan()

    def test_exact_budget_and_low_budget(self):
        p = self.plan()
        q = self.plan(budget=p["total"])
        self.assertEqual(q["total"], q["budget"])
        q = self.plan(budget=500)
        self.assertGreater(q["total"], q["budget"])
        self.assertEqual(q["total"], sum(q["costs"].values()))

    def test_room_and_vehicle_group_costs(self):
        p = self.plan(travellers=5, shared=True)
        q = self.plan(travellers=5, shared=False)
        self.assertEqual(p["rooms"], 3)
        self.assertEqual(q["rooms"], 5)
        self.assertEqual(p["costs"]["Transport"], 40 * 18 * 2)
        self.assertGreater(q["costs"]["Accommodation"], p["costs"]["Accommodation"])

    def test_oneway_and_roundtrip(self):
        one = self.plan(roundtrip=False)
        two = self.plan(roundtrip=True)
        self.assertEqual(two["locations"][-1], two["locations"][0])
        self.assertEqual(two["costs"]["Transport"], 2 * one["costs"]["Transport"])
        self.assertGreater(two["total"], one["total"])
        self.assertTrue(
            two["schedule"]["days"][-1][-1]["title"].endswith("Dehradun, Uttarakhand")
        )

    def test_multi_city_duration_limit(self):
        with patch.object(
            planner,
            "get_driving_route",
            return_value={
                "distance_km": 200,
                "duration_minutes": 540,
                "coordinates": [],
            },
        ):
            with self.assertRaisesRegex(planner.PlanningError, "No itinerary fits"):
                self.plan(destinations=["Mussoorie", "Rishikesh"], days=1)
        p = self.plan(destinations=["Mussoorie", "Rishikesh"], days=3)
        self.assertEqual(len(p["legs"]), 2)
        self.assertEqual(
            {x["city"] for x in p["locations"]}, {"Dehradun", "Mussoorie", "Rishikesh"}
        )

    def test_road_timeout_rail_fallback(self):
        with patch.object(
            planner, "get_driving_route", side_effect=RuntimeError("provider offline")
        ):
            p = self.plan(destinations=["Rishikesh"])
            self.assertIn(p["legs"][0]["mode"], ("Train", "Taxi estimate"))
            q = self.plan(destinations=["Mussoorie"])
            self.assertTrue(q["uses_road_fallback"])
            self.assertEqual(q["legs"][0]["mode"], "Taxi estimate")
        with patch.object(planner, "get_driving_route", return_value=None):
            with self.assertRaisesRegex(planner.PlanningError, "No supported"):
                self.plan(destinations=["Mussoorie"])

    def test_invalid_road_response_rail_fallback(self):
        with patch.object(planner, "get_driving_route", return_value={"bad": "data"}):
            p = self.plan(destinations=["Rishikesh"])
            self.assertEqual(p["legs"][0]["mode"], "Train")

    def test_andaman_connection_both_directions(self):
        p = self.plan(
            origin="LKO",
            destinations=["Sri Vijaya Puram"],
            days=4,
            budget=100000,
            roundtrip=True,
        )
        self.assertEqual(p["locations"][0]["city"], "Lucknow")
        for leg in p["legs"]:
            self.assertIn("Flight via", leg["mode"])
            self.assertEqual(len(leg["via_points"]), 1)
        self.assertEqual(p["locations"][-1], p["locations"][0])

    def test_unmodelled_ferry_not_faked(self):
        with self.assertRaisesRegex(planner.PlanningError, "Ferry routes"):
            self.plan(origin="Lucknow", destinations=["Kavaratti"])

    def test_delhi_alias_and_catalogue_matching(self):
        result = planner.resolve_location("delhi", PLACES, ACCESS)
        self.assertEqual(result["city"], "New Delhi")
        self.assertTrue(result["airport_access"])
        with patch.object(
            planner,
            "find_location",
            return_value={
                "name": "City Center, Lucknow, India",
                "latitude": 26.85,
                "longitude": 80.95,
                "city_hint": "Lucknow",
                "state_hint": "Uttar Pradesh",
            },
        ):
            result = planner.resolve_location("City Center", PLACES, ACCESS)
            self.assertEqual(result["city"], "Lucknow")
            self.assertTrue(result["airport_access"])

    def test_extreme_budget_and_invalid_interest(self):
        with self.assertRaises(planner.PlanningError):
            self.plan(budget=10**1000)
        with self.assertRaises(planner.PlanningError):
            self.plan(interests=[["Nature"]])

    def test_trip_limit_six_destinations(self):
        locations = [
            {
                "id": i,
                "name": f"City {i}",
                "state": "Uttarakhand",
                "latitude": 30.0 + i / 100,
                "longitude": 78.1,
            }
            for i in range(1, 8)
        ]
        attractions = [
            {
                "name": f"Attraction {i}",
                "city": f"City {i}",
                "state": "Uttarakhand",
                "category": "nature",
                "entry_fee": 0,
                "visit_time": 1,
            }
            for i in range(2, 8)
        ]
        with (
            patch.object(planner, "list_destinations", return_value=locations),
            patch.object(planner, "list_transport_access", return_value={}),
            patch.object(planner, "list_attractions", return_value=attractions),
        ):
            result = planner.plan_trip(
                "City 1",
                [f"City {i}" for i in range(2, 8)],
                20,
                30,
                1000000,
                True,
                ["Nature"],
                return_home=True,
            )
        self.assertEqual(len(result["legs"]), 7)
        self.assertEqual(len(result["schedule"]["days"]), 30)
        self.assertEqual(result["rooms"], 10)
        self.assertEqual(result["locations"][0], result["locations"][-1])
