"""Road routing and transparent illustrative transport estimates."""

import math
import os
import requests
import streamlit as st

OSRM_URL = os.environ.get(
    "ROAM_ROUTER_URL", "https://router.project-osrm.org/route/v1/driving"
).rstrip("/")


def coordinates_of(location):
    lat, lon = float(location["latitude"]), float(location["longitude"])
    if not (
        math.isfinite(lat)
        and math.isfinite(lon)
        and -90 <= lat <= 90
        and -180 <= lon <= 180
    ):
        raise ValueError("Invalid location coordinates.")
    return lat, lon


@st.cache_data(ttl=3600, show_spinner=False)
def get_driving_route(start, destination):
    if os.environ.get("ROAM_OFFLINE_DEMO", "").lower() in {"1", "true", "yes"}:
        raise RuntimeError("Live road routing is disabled in offline demo mode.")
    try:
        a_lat, a_lon = coordinates_of(start)
        b_lat, b_lon = coordinates_of(destination)
        coords = f"{a_lon},{a_lat};{b_lon},{b_lat}"
        r = requests.get(
            f"{OSRM_URL}/{coords}",
            params={"overview": "full", "geometries": "geojson"},
            headers={
                "User-Agent": os.environ.get(
                    "ROAM_USER_AGENT",
                    "RoamIndia/student-portfolio-1.0 (educational local use)",
                )
            },
            timeout=(4, 10),
        )
        r.raise_for_status()
        data = r.json()
        if data.get("code") == "NoRoute" or (
            data.get("code") == "Ok" and not data.get("routes")
        ):
            return None
        if data.get("code") != "Ok":
            raise ValueError("Routing provider returned an unexpected result.")
        route = data["routes"][0]
        distance = float(route["distance"]) / 1000
        duration = float(route["duration"]) / 60
        geometry = route.get("geometry", {}).get("coordinates", [])
        if not (
            math.isfinite(distance)
            and math.isfinite(duration)
            and distance > 0
            and duration > 0
        ):
            raise ValueError("Invalid route distance or duration.")
        clean = []
        for lon, lat in geometry:
            if (
                math.isfinite(lon)
                and math.isfinite(lat)
                and -180 <= lon <= 180
                and -90 <= lat <= 90
            ):
                clean.append([lon, lat])
        return {
            "distance_km": round(distance, 2),
            "duration_minutes": round(duration, 1),
            "coordinates": clean,
        }
    except (
        requests.RequestException,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        IndexError,
    ) as exc:
        raise RuntimeError("Driving route lookup is temporarily unavailable.") from exc


def straight_line_km(start, destination):
    a_lat, a_lon = coordinates_of(start)
    b_lat, b_lon = coordinates_of(destination)
    lat1, lon1, lat2, lon2 = map(math.radians, (a_lat, a_lon, b_lat, b_lon))
    h = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    )
    return 6371 * 2 * math.asin(min(1, math.sqrt(max(0, h))))


def estimate_road_fallback(start, destination):
    """Rough mainland-only backup when the routing provider is unreachable.

    Not actual road geometry. Mountainous journeys use a larger distance
    multiplier, slower speed and additional transfer allowance.
    """
    mountain_states = {
        "Uttarakhand",
        "Himachal Pradesh",
        "Sikkim",
        "Arunachal Pradesh",
        "Ladakh",
        "Jammu and Kashmir",
        "Nagaland",
        "Manipur",
        "Mizoram",
        "Meghalaya",
    }
    hills = bool({start.get("state"), destination.get("state")} & mountain_states)
    distance = straight_line_km(start, destination) * (1.6 if hills else 1.35)
    hours = distance / (30 if hills else 45) + 1
    return {
        "distance_km": round(distance, 1),
        "duration_minutes": round(hours * 60, 1),
        "coordinates": [],
    }


def estimate_nonroad_route(start, destination, mode, train_rate=1.8, flight_rate=5.5):
    straight = straight_line_km(start, destination)
    if mode == "Train":
        distance = straight * 1.20
        hours = max(1, distance / 55 + 1)
        rate = float(train_rate)
        note = "Indicative rail estimate only; not a live fare or schedule."
    elif mode == "Flight":
        distance = straight
        hours = max(1, distance / 650 + 2.5)
        rate = float(flight_rate)
        note = "Indicative air estimate only; not a live fare or schedule."
    else:
        raise ValueError("Unsupported mode: " + str(mode))
    if not math.isfinite(rate) or rate < 0:
        raise ValueError("Transport rates must be finite and nonnegative.")
    return {
        "distance_km": round(distance, 1),
        "duration_hours": round(hours, 2),
        "estimated_cost": round(distance * rate, 2),
        "note": note,
    }
