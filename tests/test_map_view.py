from unittest import TestCase
import folium
from map_view import build_map, attraction_map_url, coordinates


def sample_plan():
    a = {"name": "Dehradun, Uttarakhand", "latitude": 30.3165, "longitude": 78.0322}
    b = {"name": "Rishikesh, Uttarakhand", "latitude": 30.0869, "longitude": 78.2676}
    point = {
        "name": "Triveni Ghat",
        "city": "Rishikesh",
        "state": "Uttarakhand",
        "latitude": 30.10375,
        "longitude": 78.30487,
    }
    unlocated = {
        "name": "Ganga rafting (seasonal)",
        "city": "Rishikesh",
        "state": "Uttarakhand",
    }
    return {
        "locations": [a, b, a],
        "return_home": True,
        "legs": [
            {
                "from_name": a["name"],
                "to_name": b["name"],
                "mode": "Taxi",
                "coordinates": [[78.0322, 30.3165], [78.20, 30.4], [78.2676, 30.0869]],
            },
            {
                "from_name": b["name"],
                "to_name": a["name"],
                "mode": "Train",
                "coordinates": [],
            },
        ],
        "schedule": {"chosen": {b["name"]: [point, unlocated]}},
    }


class MapTests(TestCase):
    def test_map_adds_real_attraction_pin_only_and_bounds_include_route(self):
        m = build_map(sample_plan())
        markers = [
            child for child in m._children.values() if isinstance(child, folium.Marker)
        ]
        self.assertEqual(len(markers), 3)  # two cities, one sourced attraction
        self.assertIn([30.10375, 78.30487], [x.location for x in markers])
        bounds = next(
            child
            for child in m._children.values()
            if isinstance(child, folium.FitBounds)
        )
        self.assertIn((30.4, 78.20), [tuple(x) for x in bounds.bounds])
        self.assertEqual(bounds.options["maxZoom"], 13)

    def test_destination_focus_excludes_intercity_geometry(self):
        m = build_map(sample_plan(), focus="Rishikesh, Uttarakhand")
        self.assertEqual(m.location, [30.0869, 78.2676])
        self.assertEqual(
            len([x for x in m._children.values() if isinstance(x, folium.Marker)]), 2
        )
        self.assertFalse(
            any(isinstance(x, folium.PolyLine) for x in m._children.values())
        )
        self.assertTrue(
            any(isinstance(x, folium.FitBounds) for x in m._children.values())
        )

    def test_unmapped_locations_have_search_url_without_fake_coordinate(self):
        a = sample_plan()["schedule"]["chosen"]["Rishikesh, Uttarakhand"][1]
        self.assertIsNone(coordinates(a))
        self.assertIn("Ganga+rafting", attraction_map_url(a))
        self.assertIn("Rishikesh", attraction_map_url(a))
        self.assertIsNone(coordinates({"latitude": "nan", "longitude": 0}))
