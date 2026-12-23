"""Map the estimated inter-city journey and independently sourced attraction points."""

from html import escape
from math import isfinite
from urllib.parse import quote_plus
import folium

WHOLE_JOURNEY = "Whole journey"


def attraction_map_url(attraction):
    name = attraction["name"].split(" (", 1)[0]
    query = ", ".join(
        [name, attraction.get("city", ""), attraction.get("state", ""), "India"]
    )
    return "https://www.google.com/maps/search/?api=1&query=" + quote_plus(query)


def coordinates(record):
    try:
        lat, lon = float(record["latitude"]), float(record["longitude"])
        if isfinite(lat) and isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180:
            return (lat, lon)
    except (TypeError, ValueError, KeyError):
        pass
    return None


def build_map(plan, focus=WHOLE_JOURNEY, color="#a3452e"):
    places = {loc["name"]: loc for loc in plan["locations"]}
    local = focus in places
    origin = coordinates(places[focus] if local else plan["locations"][0])
    m = folium.Map(
        location=origin, tiles="OpenStreetMap", zoom_start=12 if local else 8
    )
    bounds = []
    for i, (name, loc) in enumerate(places.items()):
        if local and name != focus:
            continue
        point = coordinates(loc)
        bounds.append(point)
        title = "Start and finish" if plan["return_home"] and i == 0 else str(i + 1)
        folium.Marker(
            point,
            tooltip=f"{title}. {escape(name)}",
            popup=escape(name),
            icon=folium.Icon(color="red", icon="info-sign"),
        ).add_to(m)
    if not local:
        for leg in plan["legs"]:
            if leg["coordinates"]:
                points = [(lat, lon) for lon, lat in leg["coordinates"]]
                dash = None
            else:
                points = [
                    coordinates(places[leg["from_name"]]),
                    *leg.get("via_points", []),
                    coordinates(places[leg["to_name"]]),
                ]
                dash = "6,8"
                for via in leg.get("via_points", []):
                    folium.CircleMarker(
                        via,
                        radius=5,
                        color=color,
                        fill=True,
                        tooltip="Estimated connecting gateway",
                    ).add_to(m)
            bounds.extend(points)
            folium.PolyLine(
                points,
                color=color,
                weight=4,
                dash_array=dash,
                tooltip=escape(
                    leg["mode"] + (" · approximate straight-line guide" if dash else "")
                ),
            ).add_to(m)
    for city, attractions in plan["schedule"]["chosen"].items():
        if local and city != focus:
            continue
        for attraction in attractions:
            point = coordinates(attraction)
            if point is None:  # no false pins at the city centre
                continue
            bounds.append(point)
            url = attraction_map_url(attraction)
            folium.Marker(
                point,
                tooltip=escape(attraction["name"]),
                popup=folium.Popup(
                    f"<b>{escape(attraction['name'])}</b><br><a href='{escape(url, quote=True)}' target='_blank' rel='noopener'>Open on map</a>"
                ),
                icon=folium.Icon(color="green", icon="camera"),
            ).add_to(m)
    unique = {tuple(v) for v in bounds}
    if len(unique) > 1:
        m.fit_bounds(list(unique), padding=(28, 28), max_zoom=13)
    return m
