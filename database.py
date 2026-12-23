"""MySQL-backed travel catalogue. The Workbench script creates and seeds it."""

from contextlib import contextmanager
import os
from pathlib import Path
import tomllib
import mysql.connector
import streamlit as st
from mysql.connector import Error

CONFIG_PATH = Path(__file__).resolve().parent / ".streamlit" / "secrets.toml"


class DatabaseError(RuntimeError):
    """Friendly error with no connection credentials in the message."""


def connection_settings():
    settings = {}
    if CONFIG_PATH.exists():
        with CONFIG_PATH.open("rb") as handle:
            settings = tomllib.load(handle).get("mysql", {})
    else:
        # Hosted Streamlit secrets can also be supplied via the app settings.
        try:
            settings = dict(st.secrets.get("mysql", {}))
        except (FileNotFoundError, KeyError, st.errors.StreamlitSecretNotFoundError):
            settings = {}
    if not isinstance(settings, dict):
        raise ValueError("Invalid MySQL connection settings.")
    config = {
        "host": os.environ.get("MYSQL_HOST", settings.get("host", "127.0.0.1")),
        "port": int(os.environ.get("MYSQL_PORT", settings.get("port", 3306))),
        "user": os.environ.get("MYSQL_USER", settings.get("user", "root")),
        "password": os.environ.get("MYSQL_PASSWORD", settings.get("password", "")),
        "database": os.environ.get(
            "MYSQL_DATABASE", settings.get("database", "roam_india")
        ),
        "connection_timeout": 5,
        "charset": "utf8mb4",
    }
    # For a managed remote MySQL server, verify TLS using the provider's CA.
    ssl_ca = os.environ.get("MYSQL_SSL_CA", settings.get("ssl_ca", ""))
    if ssl_ca:
        config.update(ssl_ca=ssl_ca, ssl_verify_cert=True, ssl_verify_identity=True)
    return config


@contextmanager
def connect(config=None):
    connection = None
    try:
        connection = mysql.connector.connect(**(config if config is not None else connection_settings()))
        yield connection
    except (Error, OSError, ValueError) as exc:
        code = getattr(exc, "errno", None)
        if code == 1045:
            message = "MySQL login failed. Check your username and password in .streamlit/secrets.toml."
        elif code in (1049, 1146):
            message = "The travel database or tables are missing. Import setup_mysql.sql and update_catalogue.sql."
        elif code in (2002, 2003, 2005):
            message = "Couldn't connect to MySQL. Start the MySQL server and check your host and port."
        else:
            message = "Couldn't read the MySQL travel catalogue. Check the database setup and connection settings."
        raise DatabaseError(message) from exc
    finally:
        if connection is not None:
            connection.close()


def _fetch_rows(sql, params, config):
    with connect(config) as connection:
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute(sql, tuple(params))
            return cursor.fetchall()
        finally:
            cursor.close()


@st.cache_data(ttl=900, max_entries=128, show_spinner=False)
def _cached_rows(sql, params, config):
    """Cache only public catalogue query results; never share live connections."""
    return _fetch_rows(sql, params, config)


def query(sql, params=()):
    try:
        config = connection_settings()
    except (OSError, ValueError) as exc:
        raise DatabaseError("Couldn't read the MySQL travel catalogue. Check the database setup and connection settings.") from exc
    params = tuple(params)
    # Remote database round trips are expensive. Keep a short-lived result cache
    # for the published read-only catalogue; local setup checks remain uncached.
    if config["host"] not in {"127.0.0.1", "localhost", "::1"} and sql.lstrip().upper().startswith("SELECT"):
        return _cached_rows(sql, params, config)
    return _fetch_rows(sql, params, config)


def list_states():
    return query("SELECT name,kind FROM states ORDER BY name")


def list_destinations(states=None):
    sql = """SELECT d.id,d.name,s.name AS state,d.type,d.latitude,d.longitude
             FROM destinations d JOIN states s ON s.id=d.state_id"""
    params = []
    if states:
        sql += " WHERE s.name IN (" + ",".join("%s" for _ in states) + ")"
        params = list(states)
    return query(sql + " ORDER BY s.name,d.name", params)


def list_attractions(destination_ids):
    if not destination_ids:
        return []
    sql = (
        """SELECT a.name,a.category,a.entry_fee,a.visit_time,d.name AS city,s.name AS state,m.latitude,m.longitude,m.source_url
             FROM attractions a JOIN destinations d ON d.id=a.destination_id
             JOIN states s ON s.id=d.state_id LEFT JOIN attraction_map_points m ON m.attraction_id=a.id WHERE d.id IN ("""
        + ",".join("%s" for _ in destination_ids)
        + ") ORDER BY d.name,a.name"
    )
    return query(sql, destination_ids)


def get_legacy_cities():
    return {
        r["name"]: {
            "state": r["state"],
            "type": r["type"],
            "lat": r["latitude"],
            "lon": r["longitude"],
        }
        for r in list_destinations(["Uttarakhand"])
        if r["latitude"] is not None
    }


def get_legacy_routes():
    return query("""SELECT a.name AS `from`,b.name AS `to`,r.transport,r.cost,r.time,r.distance
                    FROM routes r JOIN destinations a ON a.id=r.source_id
                    JOIN destinations b ON b.id=r.destination_id""")


def list_curated_destinations(states=None):
    sql = """SELECT d.id,d.name,s.name AS state,d.type,d.latitude,d.longitude
             FROM destinations d JOIN states s ON s.id=d.state_id
             WHERE EXISTS(SELECT 1 FROM attractions a WHERE a.destination_id=d.id)"""
    params = []
    if states:
        sql += " AND s.name IN (" + ",".join("%s" for _ in states) + ")"
        params = list(states)
    return query(sql + " ORDER BY s.name,d.name", params)


def list_transport_access():
    return {
        row["destination_id"]: row
        for row in query(
            "SELECT destination_id,road_region,rail_access,airport_access FROM destination_transport"
        )
    }


if __name__ == "__main__":
    try:
        states = list_states()
        destinations = list_destinations()
        attractions = list_attractions([row["id"] for row in destinations])
        curated = list_curated_destinations()
        profiles = list_transport_access()
        coords = sum(
            row["latitude"] is not None and row["longitude"] is not None
            for row in destinations
        )
        print(
            f"Connected to MySQL; states/UTs: {len(states)}, destinations: {len(destinations)}, attractions: {len(attractions)}"
        )
        print(
            f"Curated destinations: {len(curated)}, stored coordinates: {coords}, transport profiles: {len(profiles)}"
        )
    except DatabaseError as exc:
        print(str(exc))
        raise SystemExit(1)
