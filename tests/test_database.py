import sqlite3, unittest, tempfile, os
from pathlib import Path
from unittest.mock import Mock, patch
from mysql.connector import Error
import database, planner
from tests.catalogue_fixture import catalogue, Connection


class CatalogueTests(unittest.TestCase):
    def test_real_catalogue_interest_changes_rishikesh_plan(self):
        with (
            catalogue() as path,
            patch.object(
                database.mysql.connector,
                "connect",
                side_effect=lambda **kw: Connection(path, **kw),
            ),
            patch.object(
                planner,
                "get_driving_route",
                return_value={
                    "distance_km": 45,
                    "duration_minutes": 90,
                    "coordinates": [],
                },
            ),
        ):
            args = ("Dehradun", ["Rishikesh, Uttarakhand"], 2, 2, 15000, True)
            adventure = planner.plan_trip(*args, ["Adventure"], return_home=True)
            spiritual = planner.plan_trip(*args, ["Spirituality"], return_home=True)
            a = adventure["schedule"]["chosen"]["Rishikesh, Uttarakhand"]
            b = spiritual["schedule"]["chosen"]["Rishikesh, Uttarakhand"]
            self.assertEqual(a[0]["category"], "adventure")
            self.assertEqual(b[0]["category"], "spiritual")
            self.assertNotIn("adventure", [x["category"] for x in b])
            self.assertGreater(
                adventure["costs"]["Activities"], spiritual["costs"]["Activities"]
            )

    def test_curated_adventure_coverage(self):
        with catalogue() as path:
            db = sqlite3.connect(path)
            rows = db.execute(
                "SELECT d.name,a.name,a.entry_fee FROM attractions a JOIN destinations d ON a.destination_id=d.id WHERE a.category='adventure' AND a.entry_fee>0"
            ).fetchall()
            self.assertEqual(
                {x[0] for x in rows},
                {"Rishikesh", "Manali", "Darjeeling", "Margao", "Sri Vijaya Puram"},
            )
            self.assertTrue(all("operator" in x[1] for x in rows))
            db.close()

    def test_seed_counts_foreign_keys_idempotent(self):
        with catalogue() as path:
            db = sqlite3.connect(path)
            expected = {
                "states": 36,
                "destinations": 81,
                "attractions": 66,
                "routes": 9,
                "hotels": 6,
                "destination_transport": 81,
                "attraction_map_points": 24,
            }
            self.assertEqual(
                {
                    table: db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                    for table in expected
                },
                expected,
            )
            self.assertFalse(db.execute("PRAGMA foreign_key_check").fetchall())
            self.assertEqual(
                db.execute(
                    "SELECT COUNT(*) FROM destinations WHERE latitude IS NOT NULL AND longitude IS NOT NULL"
                ).fetchone()[0],
                79,
            )
            self.assertEqual(
                db.execute(
                    "SELECT COUNT(*) FROM destinations d WHERE EXISTS(SELECT 1 FROM attractions a WHERE a.destination_id=d.id) AND (latitude IS NULL OR longitude IS NULL)"
                ).fetchone()[0],
                0,
            )
            self.assertEqual(
                db.execute(
                    "SELECT latitude FROM destinations WHERE name='Dehradun'"
                ).fetchone()[0],
                30.3165,
            )
            db.close()
            with patch.object(
                database.mysql.connector,
                "connect",
                side_effect=lambda **kw: Connection(path, **kw),
            ):
                states = database.list_states()
                self.assertEqual(len(states), 36)
                curated = database.list_curated_destinations()
                self.assertEqual(len(curated), 55)
                self.assertTrue(
                    all(database.list_curated_destinations([s["name"]]) for s in states)
                )
                rows = database.list_destinations(["Uttarakhand"])
                self.assertTrue(all(r["state"] == "Uttarakhand" for r in rows))
                self.assertEqual(database.list_destinations(["' OR 1=1; --"]), [])
                self.assertEqual(database.list_attractions([]), [])
                self.assertEqual(len(database.list_transport_access()), 81)

    def test_known_city_coordinates_do_not_need_public_geocoder(self):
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
                "find_location",
                side_effect=AssertionError("unexpected geocoder request"),
            ):
                with patch.object(
                    planner,
                    "get_driving_route",
                    return_value={
                        "distance_km": 500,
                        "duration_minutes": 360,
                        "coordinates": [],
                    },
                ):
                    result = planner.plan_trip(
                        "LKO", ["Jaipur, Rajasthan"], 2, 3, 20000, True, []
                    )
                    self.assertEqual(result["locations"][0]["city"], "Lucknow")
                    self.assertEqual(result["locations"][1]["city"], "Jaipur")

    def test_parameterized_queries_and_cleanup(self):
        conn = Mock()
        cur = Mock()
        conn.cursor.return_value = cur
        cur.fetchall.return_value = []
        with patch.object(database.mysql.connector, "connect", return_value=conn):
            database.list_destinations(["Rajasthan", "Uttar Pradesh"])
            sql, params = cur.execute.call_args.args
            self.assertIn("IN (%s,%s)", sql)
            self.assertEqual(params, ("Rajasthan", "Uttar Pradesh"))
            cur.close.assert_called_once()
            conn.close.assert_called_once()

    def test_database_errors_are_friendly(self):
        for errno, fragment in (
            (1045, "login failed"),
            (1049, "missing"),
            (1146, "missing"),
            (2003, "Couldn't connect"),
        ):
            with (
                self.subTest(errno=errno),
                patch.object(
                    database.mysql.connector,
                    "connect",
                    side_effect=Error("raw server message", errno=errno),
                ),
            ):
                with self.assertRaises(database.DatabaseError) as ctx:
                    database.list_states()
                self.assertIn(fragment, str(ctx.exception))
                self.assertNotIn("raw server message", str(ctx.exception))

    def test_local_config_and_environment_precedence(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "secrets.toml"
            path.write_text('[mysql]\nuser="demo"\npassword="test-only"\nport=3307\n')
            with (
                patch.object(database, "CONFIG_PATH", path),
                patch.dict(
                    os.environ,
                    {"MYSQL_PORT": "3308", "MYSQL_USER": "env-user"},
                    clear=True,
                ),
            ):
                settings = database.connection_settings()
                self.assertEqual(settings["user"], "env-user")
                self.assertEqual(settings["port"], 3308)
                self.assertEqual(settings["password"], "test-only")

    def test_remote_tls_configuration(self):
        with (
            tempfile.TemporaryDirectory() as d,
            patch.object(database, "CONFIG_PATH", Path(d) / "none.toml"),
            patch.object(database.st, "secrets", {}),
        ):
            with patch.dict(
                os.environ,
                {"MYSQL_HOST": "host.example", "MYSQL_SSL_CA": "/tmp/test-ca.pem"},
                clear=True,
            ):
                settings = database.connection_settings()
                self.assertEqual(settings["host"], "host.example")
                self.assertTrue(settings["ssl_verify_cert"])
                self.assertTrue(settings["ssl_verify_identity"])

