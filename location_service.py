"""India-only geocoding; cached public Nominatim lookups."""

import math
import os
import time
import requests
import streamlit as st


@st.cache_data(ttl=86400, show_spinner=False)
def find_location(place_name):
    query = place_name.strip()
    if not query:
        return None
    if os.environ.get("ROAM_OFFLINE_DEMO", "").lower() in {"1", "true", "yes"}:
        raise RuntimeError(
            "This demo uses the stored city catalogue. Enter a listed starting city in India."
        )
    try:
        # Keep local-use requests spaced. Public deployment needs a provider with
        # appropriate quota/usage terms, not an unrestricted public demo service.
        time.sleep(1.1)
        response = requests.get(
            os.environ.get(
                "ROAM_GEOCODER_URL", "https://nominatim.openstreetmap.org/search"
            ),
            params={
                "q": query,
                "countrycodes": "in",
                "format": "jsonv2",
                "addressdetails": 1,
                "limit": 1,
            },
            headers={
                "User-Agent": os.environ.get(
                    "ROAM_USER_AGENT",
                    "RoamIndia/student-portfolio-1.0 (educational local use)",
                )
            },
            timeout=(4, 12),
        )
        response.raise_for_status()
        rows = response.json()
        if not isinstance(rows, list):
            raise ValueError("Unexpected geocoding data")
        if not rows:
            return None
        item = rows[0]
        lat, lon = float(item["lat"]), float(item["lon"])
        address = item.get("address") or {}
        if not (
            math.isfinite(lat)
            and math.isfinite(lon)
            and -90 <= lat <= 90
            and -180 <= lon <= 180
        ):
            raise ValueError("Invalid geocoding coordinates")
        if address.get("country_code", "in").lower() != "in":
            return None
        return {
            "name": str(item.get("display_name") or query),
            "latitude": lat,
            "longitude": lon,
            "city_hint": address.get("city")
            or address.get("town")
            or address.get("village"),
            "state_hint": address.get("state"),
        }
    except (
        requests.RequestException,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
    ) as exc:
        raise RuntimeError(
            "Location lookup is unavailable. Check your internet connection and retry."
        ) from exc
