"""Offline checks for the day scheduler and automatic transport planner."""

import unittest
from unittest.mock import patch
import planner
from schedule import allocate_days, build_schedule, DAY_HOURS


class JourneyTests(unittest.TestCase):
    def test_no_impossible_day(self):
        legs = [dict(from_name="A", to_name="B", mode="Taxi", hours=9)]
        attractions = {"B": [{"name": "Site", "category": "nature", "visit_time": 2}]}
        plan, minimum = build_schedule(legs, attractions, [], 1)
        self.assertIsNone(plan)
        self.assertEqual(minimum, 2)
        plan, _ = build_schedule(legs, attractions, [], 2)
        self.assertEqual(len(plan["days"]), 2)
        self.assertTrue(
            all(sum(x["hours"] for x in day) <= DAY_HOURS for day in plan["days"])
        )

    def test_island_access(self):
        a = dict(
            name="Delhi",
            city="New Delhi",
            region="mainland",
            rail_access=True,
            airport_access=True,
            latitude=28.6,
            longitude=77.2,
        )
        b = dict(
            name="Sri Vijaya Puram",
            city="Sri Vijaya Puram",
            region="andaman",
            rail_access=False,
            airport_access=True,
            latitude=11.6,
            longitude=92.7,
        )
        with patch.object(planner, "get_driving_route") as road:
            self.assertEqual(planner.transport_options(a, b, 2), [])
            road.assert_not_called()
        a.update(city="Chennai", name="Chennai", latitude=13.1, longitude=80.2)
        with patch.object(planner, "get_driving_route") as road:
            modes = planner.transport_options(a, b, 2)
            self.assertEqual([x["mode"] for x in modes], ["Flight"])
            road.assert_not_called()

    def test_group_cost(self):
        a = dict(
            name="A",
            city="A",
            region="mainland",
            rail_access=False,
            airport_access=False,
        )
        b = dict(
            name="B",
            city="B",
            region="mainland",
            rail_access=False,
            airport_access=False,
        )
        with patch.object(
            planner,
            "get_driving_route",
            return_value={
                "distance_km": 100,
                "duration_minutes": 120,
                "coordinates": [],
            },
        ):
            self.assertEqual(planner.transport_options(a, b, 2)[0]["cost"], 1800)
            self.assertEqual(planner.transport_options(a, b, 5)[0]["cost"], 3600)

    def test_full_planner(self):
        places = [
            {
                "id": 1,
                "name": "Dehradun",
                "state": "Uttarakhand",
                "latitude": 30.3,
                "longitude": 78.0,
            },
            {
                "id": 2,
                "name": "Mussoorie",
                "state": "Uttarakhand",
                "latitude": 30.5,
                "longitude": 78.0,
            },
            {
                "id": 3,
                "name": "Rishikesh",
                "state": "Uttarakhand",
                "latitude": 30.1,
                "longitude": 78.3,
            },
        ]
        attractions = [
            {
                "name": "A spot",
                "city": "Mussoorie",
                "state": "Uttarakhand",
                "category": "nature",
                "visit_time": 2,
                "entry_fee": 0,
            },
            {
                "name": "B spot",
                "city": "Rishikesh",
                "state": "Uttarakhand",
                "category": "spiritual",
                "visit_time": 2,
                "entry_fee": 0,
            },
        ]
        with (
            patch.object(planner, "list_destinations", return_value=places),
            patch.object(planner, "list_attractions", return_value=attractions),
            patch.object(planner, "list_transport_access", return_value={}),
            patch.object(
                planner,
                "get_driving_route",
                return_value={
                    "distance_km": 100,
                    "duration_minutes": 240,
                    "coordinates": [],
                },
            ),
        ):
            with self.assertRaisesRegex(planner.PlanningError, "No itinerary fits"):
                planner.plan_trip(
                    "Dehradun",
                    ["Mussoorie, Uttarakhand", "Rishikesh, Uttarakhand"],
                    2,
                    1,
                    30000,
                    True,
                    [],
                )
            result = planner.plan_trip(
                "Dehradun",
                ["Mussoorie, Uttarakhand", "Rishikesh, Uttarakhand"],
                2,
                3,
                500,
                True,
                [],
            )
            self.assertGreater(result["total"], result["budget"])
            self.assertEqual(len(result["schedule"]["days"]), 3)
            self.assertEqual(len(result["legs"]), 2)
            self.assertEqual(result["costs"]["Transport"], 3600)
            self.assertEqual(
                {a["name"] for a in result["attractions"]}, {"A spot", "B spot"}
            )


if __name__ == "__main__":
    unittest.main()
