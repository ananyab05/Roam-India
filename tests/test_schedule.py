import unittest
from schedule import DAY_HOURS, allocate_days, build_schedule, visit_hours, entry_fee


def attraction(name="Museum", duration=1.5, fee=0, category="history"):
    return {
        "name": name,
        "visit_time": duration,
        "entry_fee": fee,
        "category": category,
    }


def leg(a="A", b="B", hours=2):
    return {"from_name": a, "to_name": b, "mode": "Taxi", "hours": hours}


class ScheduleTests(unittest.TestCase):
    def test_invalid_duration_and_fee_defaults(self):
        for x in (None, -1, 0, float("inf"), "nonsense"):
            self.assertEqual(visit_hours(attraction(duration=x)), 2.0)
        for x in (None, -120, float("nan"), "bad"):
            self.assertEqual(entry_fee(attraction(fee=x)), 0.0)

    def test_nonfinite_events_rejected(self):
        for x in (-1, float("inf"), float("nan")):
            with self.assertRaises(ValueError):
                allocate_days([{"hours": x, "kind": "travel", "detail": "Taxi"}])

    def test_long_travel_split_conservation(self):
        days = allocate_days(
            [{"hours": 26, "kind": "travel", "detail": "Taxi", "title": "A-B"}]
        )
        self.assertEqual(len(days), 3)
        self.assertAlmostEqual(sum(e["hours"] for day in days for e in day), 26)
        self.assertTrue(all(sum(e["hours"] for e in day) <= DAY_HOURS for day in days))

    def test_preferences_and_shortest_fallback(self):
        rows = {
            "B": [
                attraction("Preferred", 8, 0, "nature"),
                attraction("Nearby", 1, 0, "history"),
            ]
        }
        schedule, days = build_schedule([leg(hours=7)], rows, ["Nature"], 1)
        self.assertIsNotNone(schedule)
        self.assertEqual([x["name"] for x in schedule["chosen"]["B"]], ["Nearby"])
        plan, _ = build_schedule([leg(hours=1)], rows, ["Nature"], 2)
        self.assertEqual(plan["chosen"]["B"][0]["name"], "Preferred")

    def test_optional_fee_limit(self):
        rows = {
            "B": [attraction("Free museum", 1, 0), attraction("Expensive site", 1, 900)]
        }
        plan, _ = build_schedule(
            [leg(hours=1)], rows, [], 2, entry_budget_per_person=500
        )
        self.assertEqual([x["name"] for x in plan["chosen"]["B"]], ["Free museum"])

    def test_interest_specific_paid_activity_and_notice(self):
        rows = {
            "B": [
                attraction("Triveni Ghat", 1, 0, "spiritual"),
                attraction("Lakshman Jhula area", 1.5, 0, "sightseeing"),
                attraction("Ganga rafting", 3, 1500, "adventure"),
            ]
        }
        adventure, _ = build_schedule(
            [leg()], rows, ["Adventure"], 2, entry_budget_per_person=2000
        )
        spiritual, _ = build_schedule(
            [leg()], rows, ["Spirituality"], 2, entry_budget_per_person=2000
        )
        self.assertEqual(adventure["chosen"]["B"][0]["name"], "Ganga rafting")
        self.assertEqual(spiritual["chosen"]["B"][0]["name"], "Triveni Ghat")
        self.assertNotIn("Ganga rafting", [a["name"] for a in spiritual["chosen"]["B"]])
        self.assertEqual(adventure["missing_interests"], [])
        history, _ = build_schedule(
            [leg()], rows, ["History"], 2, entry_budget_per_person=2000
        )
        self.assertEqual(history["missing_interests"], ["History"])

    def test_missing_attractions(self):
        plan, _ = build_schedule([leg()], {"B": []}, [], 1)
        self.assertIsNone(plan)

    def test_exact_capacity(self):
        self.assertIsNotNone(
            build_schedule([leg(hours=8)], {"B": [attraction(duration=1.5)]}, [], 1)[0]
        )
        self.assertIsNone(
            build_schedule([leg(hours=8.01)], {"B": [attraction(duration=1.5)]}, [], 1)[
                0
            ]
        )

    def test_return_is_last_event(self):
        for days in (1, 2, 4):
            plan, _ = build_schedule(
                [leg(), leg("B", "A")], {"B": [attraction()]}, [], days, True
            )
            self.assertEqual(len(plan["days"]), days)
            self.assertEqual(plan["days"][-1][-1]["title"], "B → A")
            self.assertTrue(
                all(sum(e["hours"] for e in day) <= DAY_HOURS for day in plan["days"])
            )

    def test_roundtrip_long_return(self):
        plan, _ = build_schedule(
            [leg(hours=2), leg("B", "A", hours=15)], {"B": [attraction()]}, [], 4, True
        )
        self.assertEqual(len(plan["days"]), 4)
        self.assertTrue(
            all(sum(e["hours"] for e in day) <= DAY_HOURS for day in plan["days"])
        )
        self.assertEqual(plan["days"][-1][-1]["title"], "B → A")

    def test_andaman_roundtrip_flights_not_split_and_beach_fits(self):
        outbound = {
            **leg("Lucknow", "Sri Vijaya Puram", 8.4),
            "mode": "Flight via Kolkata",
        }
        inbound = {
            **leg("Sri Vijaya Puram", "Lucknow", 8.4),
            "mode": "Flight via Kolkata",
        }
        visits = {
            "Sri Vijaya Puram": [
                attraction("Cellular Jail", 1.5, 0, "history"),
                attraction("Corbyn's Cove Beach", 1.5, 0, "nature"),
            ]
        }
        plan, _ = build_schedule([outbound, inbound], visits, ["Nature"], 3, True)
        self.assertIsNotNone(plan)
        self.assertEqual(
            [[event["kind"] for event in day] for day in plan["days"]],
            [["travel"], ["visit", "visit"], ["travel"]],
        )
        self.assertEqual(
            [
                event["hours"]
                for day in plan["days"]
                for event in day
                if event["kind"] == "travel"
            ],
            [8.4, 8.4],
        )
        self.assertEqual(plan["days"][1][0]["title"], "Corbyn's Cove Beach")

    def test_extended_connection_is_a_dedicated_travel_day(self):
        events = [
            {"kind": "visit", "hours": 2, "detail": "A", "title": "Site"},
            {
                "kind": "travel",
                "hours": 11.2,
                "detail": "Flight via Kolkata",
                "title": "A → B",
            },
            {"kind": "visit", "hours": 2, "detail": "B", "title": "Site"},
        ]
        days = allocate_days(events)
        self.assertEqual(len(days), 3)
        self.assertEqual(len(days[1]), 1)
        self.assertEqual(days[1][0]["hours"], 11.2)
        self.assertIn("extended travel day", days[1][0]["detail"])

    def test_random_schedule_conservation(self):
        import random

        rng = random.Random(145)
        for run in range(100):
            events = []
            for i in range(rng.randint(1, 10)):
                events.append(
                    {
                        "kind": "travel",
                        "title": f"Travel {i}",
                        "detail": "Taxi",
                        "hours": rng.uniform(0.1, 24),
                    }
                )
                events.append(
                    {
                        "kind": "visit",
                        "title": f"Visit {i}",
                        "detail": "City",
                        "hours": rng.uniform(0.5, 9.9),
                    }
                )
            days = allocate_days(events)
            self.assertAlmostEqual(
                sum(x["hours"] for x in events),
                sum(x["hours"] for day in days for x in day),
                places=7,
            )
            self.assertTrue(
                all(sum(x["hours"] for x in day) <= DAY_HOURS + 1e-8 for day in days)
            )
            self.assertEqual(
                [x["title"] for x in events if x["kind"] == "visit"],
                [x["title"] for day in days for x in day if x["kind"] == "visit"],
            )

    def test_extreme_travel_duration_does_not_loop(self):
        with self.assertRaises(ValueError):
            allocate_days([{"hours": 1e100, "kind": "travel", "detail": "Taxi"}])
