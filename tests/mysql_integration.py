"""Read-only MySQL catalogue check; run after importing all three SQL scripts."""

import unittest
import database


class CatalogueTests(unittest.TestCase):
    def test_data(self):
        states = database.list_states()
        self.assertEqual(sum(x["kind"] == "State" for x in states), 28)
        self.assertEqual(sum(x["kind"] == "Union territory" for x in states), 8)
        self.assertGreaterEqual(len(database.list_destinations()), 81)
        self.assertTrue(
            all(database.list_curated_destinations([x["name"]]) for x in states)
        )
        self.assertGreaterEqual(len(database.list_transport_access()), 81)
        rows = database.list_destinations()
        self.assertGreaterEqual(
            sum(r["latitude"] is not None and r["longitude"] is not None for r in rows),
            79,
        )
        self.assertTrue(
            all(
                r["latitude"] is not None and r["longitude"] is not None
                for r in database.list_curated_destinations()
            )
        )
        attractions = database.list_attractions([x["id"] for x in rows])
        self.assertGreaterEqual(len(attractions), 66)
        self.assertGreaterEqual(
            sum(
                a["latitude"] is not None and a["longitude"] is not None
                for a in attractions
            ),
            24,
        )


if __name__ == "__main__":
    unittest.main()
