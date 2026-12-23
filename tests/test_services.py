from unittest import TestCase
from unittest.mock import Mock, patch
import requests
import os
import location_service as loc
import route_service as route

A = {"name": "A", "latitude": 30.3, "longitude": 78.0}
B = {"name": "B", "latitude": 26.9, "longitude": 75.8}


def response(value):
    r = Mock()
    r.json.return_value = value
    return r


class ServiceTests(TestCase):
    def setUp(self):
        loc.find_location.clear()
        route.get_driving_route.clear()

    def test_india_only_geocoder(self):
        row = {
            "display_name": "Jaipur, India",
            "lat": "26.9",
            "lon": "75.8",
            "address": {"country_code": "in", "city": "Jaipur", "state": "Rajasthan"},
        }
        with (
            patch.object(loc.time, "sleep"),
            patch.object(loc.requests, "get", return_value=response([row])) as req,
        ):
            result = loc.find_location("Jaipur")
            self.assertEqual(result["city_hint"], "Jaipur")
            self.assertEqual(req.call_args.kwargs["params"]["countrycodes"], "in")
        loc.find_location.clear()
        row["address"]["country_code"] = "us"
        with (
            patch.object(loc.time, "sleep"),
            patch.object(loc.requests, "get", return_value=response([row])),
        ):
            self.assertIsNone(loc.find_location("Other"))

    def test_geocoder_empty_and_malformed(self):
        with (
            patch.object(loc.time, "sleep"),
            patch.object(loc.requests, "get", return_value=response([])),
        ):
            self.assertIsNone(loc.find_location("Not a city"))
        with (
            patch.object(loc.time, "sleep"),
            patch.object(loc.requests, "get", return_value=response({"bad": "reply"})),
        ):
            with self.assertRaisesRegex(RuntimeError, "Location lookup"):
                loc.find_location("Malformed")
        with (
            patch.object(loc.time, "sleep"),
            patch.object(
                loc.requests, "get", return_value=response([{"lat": "nan", "lon": "5"}])
            ),
        ):
            with self.assertRaises(RuntimeError):
                loc.find_location("Invalid")

    def test_geocoder_timeout(self):
        with (
            patch.object(loc.time, "sleep"),
            patch.object(loc.requests, "get", side_effect=requests.Timeout()),
        ):
            with self.assertRaisesRegex(RuntimeError, "temporarily|unavailable"):
                loc.find_location("Timeout")

    def test_road_geometry(self):
        data = {
            "code": "Ok",
            "routes": [
                {
                    "distance": 100000,
                    "duration": 3600,
                    "geometry": {"coordinates": [[78, 30], [75.8, 26.9]]},
                }
            ],
        }
        with patch.object(route.requests, "get", return_value=response(data)):
            r = route.get_driving_route(A, B)
            self.assertEqual(r["distance_km"], 100)
            self.assertEqual(r["duration_minutes"], 60)

    def test_road_no_route(self):
        with patch.object(
            route.requests, "get", return_value=response({"code": "NoRoute"})
        ):
            self.assertIsNone(route.get_driving_route(A, B))

    def test_road_server_failure(self):
        with patch.object(route.requests, "get", side_effect=requests.Timeout()):
            with self.assertRaises(RuntimeError):
                route.get_driving_route(A, B)

    def test_invalid_road_and_nonroad_values(self):
        with patch.object(
            route.requests,
            "get",
            return_value=response(
                {"code": "Ok", "routes": [{"distance": -50, "duration": 0}]}
            ),
        ):
            with self.assertRaises(RuntimeError):
                route.get_driving_route(A, B)
        with self.assertRaises(ValueError):
            route.estimate_nonroad_route(A, B, "Ferry")
        with self.assertRaises(ValueError):
            route.estimate_nonroad_route(A, B, "Train", train_rate=float("nan"))
        with self.assertRaises(ValueError):
            route.estimate_nonroad_route({"latitude": 91, "longitude": 0}, B, "Flight")

    def test_train_air_estimates(self):
        for mode in ("Train", "Flight"):
            r = route.estimate_nonroad_route(A, B, mode)
            self.assertGreater(r["distance_km"], 0)
            self.assertGreater(r["estimated_cost"], 0)
            self.assertGreater(r["duration_hours"], 0)
            self.assertIn("not a live fare", r["note"])

    def test_offline_mode_does_not_call_public_api(self):
        with (
            patch.dict(os.environ, {"ROAM_OFFLINE_DEMO": "true"}),
            patch.object(loc.requests, "get") as request,
        ):
            with self.assertRaisesRegex(RuntimeError, "stored city catalogue"):
                loc.find_location("Any new city")
            with self.assertRaisesRegex(RuntimeError, "offline demo"):
                route.get_driving_route(A, B)
            request.assert_not_called()
