"""Verify remote catalogue caching without connecting to a live database."""
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import database
from streamlit.testing.v1 import AppTest
from tests.catalogue_fixture import catalogue, Connection

ROOT = Path(__file__).resolve().parents[1]


class CataloguePerformanceTests(TestCase):
    def setUp(self):
        database._cached_rows.clear()
        self.addCleanup(database._cached_rows.clear)

    def test_remote_reads_are_cached_and_copies_are_isolated(self):
        with (
            catalogue() as path,
            patch.dict(database.os.environ, {"MYSQL_HOST": "test.example"}),
            patch.object(database.mysql.connector, "connect",
                         side_effect=lambda **kw: Connection(path, **kw)) as connect,
        ):
            first = database.list_states()
            first.clear()
            self.assertEqual(len(database.list_states()), 36)
            self.assertEqual(connect.call_count, 1)
            with patch.dict(database.os.environ, {"MYSQL_HOST": "other.example"}):
                self.assertEqual(len(database.list_states()), 36)
            self.assertEqual(connect.call_count, 2)

    def test_state_changes_do_not_reconnect(self):
        with (
            catalogue() as path,
            patch.dict(database.os.environ, {"MYSQL_HOST": "test.example"}),
            patch.object(database.mysql.connector, "connect",
                         side_effect=lambda **kw: Connection(path, **kw)) as connect,
        ):
            a = AppTest.from_file(str(ROOT / "main.py"), default_timeout=40).run()
            a.button[0].click().run()
            a.multiselect[0].set_value(["Uttarakhand"]).run()
            self.assertFalse(a.exception)
            self.assertIn("Rishikesh, Uttarakhand", a.multiselect[1].options)
            initial_count = connect.call_count
            a.multiselect[0].set_value(["Rajasthan"]).run()
            self.assertIn("Jaipur, Rajasthan", a.multiselect[1].options)
            a.multiselect[1].set_value(["Jaipur, Rajasthan"]).run()
            self.assertFalse(a.exception)
            self.assertEqual(connect.call_count, initial_count)
