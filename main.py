"""Roam India — a simple travel-magazine landing page and automatic trip planner."""

from html import escape
from math import ceil
import os
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium
from map_view import build_map, attraction_map_url, coordinates, WHOLE_JOURNEY
import hashlib
from database import (
    DatabaseError,
    list_states,
    list_curated_destinations,
    list_transport_access,
)
from planner import plan_trip, label, PlanningError, RATES, MODE_ICON
from theme import apply_theme, ASSETS, TERRACOTTA

st.set_page_config(page_title="Roam India", page_icon="🧭", layout="wide")
apply_theme()
if "page" not in st.session_state:
    st.session_state.page = "home"
if "journey" not in st.session_state:
    st.session_state.journey = None

st.markdown('<div class="brand">ROAM INDIA</div>', unsafe_allow_html=True)


def clear_journey():
    st.session_state.journey = None


def go(page):
    clear_journey()
    st.session_state.page = page


if st.session_state.page == "home":
    left, right = st.columns([1, 1.35], vertical_alignment="center")
    with left:
        st.markdown(
            '<h1 class="hero-title">Discover India, <br>one journey at a time.</h1>',
            unsafe_allow_html=True,
        )
        st.button("Plan my journey", type="primary", on_click=go, args=("planner",))
    with right:
        # Use native Streamlit image elements, not embedded HTML image data.
        # Images keep their own aspect ratio without cropping.
        first, second = st.columns(2, gap="small")
        with first:
            st.image(str(ASSETS / "taj_mahal.jpg"), width="stretch")
            st.image(str(ASSETS / "rishikesh.jpg"), width="stretch")
        with second:
            st.image(str(ASSETS / "hawa_mahal.jpg"), width="stretch")
            st.image(str(ASSETS / "kerala.jpg"), width="stretch")
        # Do not display the photographer names on the landing page. Keep them
        # accessible via a small, closed credit disclosure for licensed photos.
        st.html("""<details style="font-size:.75rem;color:#776459;text-align:right">
        <summary style="cursor:pointer">Photo credits</summary>
        <span><a href="https://commons.wikimedia.org/wiki/File:Taj_Mahal_FV.jpg">Chandra.sunil</a>
        (<a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>),
        <a href="https://commons.wikimedia.org/wiki/File:Front_view_of_the_Hawa_Mahal.jpg">Avantica David</a>
        (<a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a>),
        <a href="https://commons.wikimedia.org/wiki/File:Rishikesh,_Lakshman_Jhula.jpg">McKay Savage</a>
        (<a href="https://creativecommons.org/licenses/by/2.0/">CC BY 2.0</a>),
        <a href="https://commons.wikimedia.org/wiki/File:The_Backwaters_of_Alleppey.jpg">Samson Joseph</a>
        (<a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>).</span>
        </details>""")
    st.stop()

st.button("← Back to home", on_click=go, args=("home",))
st.header("Build your trip")
if os.environ.get("ROAM_OFFLINE_DEMO", "").lower() in {"1", "true", "yes"}:
    st.info(
        "Demo mode: stored city locations and illustrative transport estimates; no live geocoding or routing calls."
    )
try:
    states = list_states()
    # Check the additive migration has been imported before asking for a journey.
    list_transport_access()
except DatabaseError as exc:
    st.error(str(exc))
    st.info(
        "Make sure MySQL is running and the update_catalogue.sql script has been imported."
    )
    st.stop()

with st.container(border=True):
    origin = st.text_input(
        "Starting point (city, state)",
        placeholder="e.g. Dehradun, Uttarakhand",
        key="origin",
        on_change=clear_journey,
    )
    selected_states = st.multiselect(
        "Which states / union territories would you like to visit?",
        [row["name"] for row in states],
        key="states",
        on_change=clear_journey,
    )
    try:
        options = (
            [label(row) for row in list_curated_destinations() if row["state"] in selected_states]
            if selected_states
            else []
        )
    except DatabaseError as exc:
        st.error(str(exc))
        st.stop()
    if "destinations" in st.session_state:
        st.session_state.destinations = [
            x for x in st.session_state.destinations if x in options
        ]
    selected = st.multiselect(
        "Choose destinations",
        options,
        placeholder="Select up to six destinations",
        key="destinations",
        on_change=clear_journey,
        max_selections=6,
        disabled=not bool(options),
    )
    if selected_states and not options:
        st.info("We haven't added attraction records for these selected states yet.")
    if "Lakshadweep" in selected_states:
        st.caption("Note: ferry connections to Lakshadweep are not currently modelled.")

with st.form("trip_details", border=True):
    st.subheader("Trip details")
    a, b, c = st.columns(3)
    travellers = a.number_input("Travellers", 1, 20, 2)
    days = b.number_input("Trip duration (days)", 1, 30, 3)
    budget = c.number_input("Total budget (₹)", 500, 10000000, 20000, step=500)
    return_home = st.checkbox("Return to my starting point (round trip)")
    interests = st.multiselect(
        "What do you enjoy? (optional)",
        ["Nature", "Adventure", "History", "Spirituality", "Sightseeing"],
    )
    room = st.radio(
        "Accommodation",
        ["Shared rooms", "Separate room for each traveller"],
        horizontal=True,
        help="Shared rooms assume up to two travellers in each room.",
    )
    generate = st.form_submit_button("Plan my journey", type="primary")

if generate:
    st.session_state.journey = None
    if not origin.strip() or not selected:
        st.warning("Enter your starting point and choose at least one destination.")
    else:
        progress = st.progress(0, text="Planning your journey…")
        try:
            st.session_state.journey = plan_trip(
                origin,
                selected,
                travellers,
                days,
                budget,
                room == "Shared rooms",
                interests,
                progress=lambda value: progress.progress(
                    value, text="Planning your journey…"
                ),
                return_home=return_home,
            )
        except (PlanningError, DatabaseError, RuntimeError) as exc:
            st.warning(str(exc))
        except Exception:
            # Keep technical details in server logs, never in the public UI.
            import logging

            logging.exception("Unexpected planning failure")
            st.error(
                "We couldn't complete the trip right now. Check your connection and try again."
            )
        finally:
            progress.empty()

saved = st.session_state.journey
if not saved:
    st.stop()


def money(amount):
    return f"₹{amount:,.0f}"


def route_map(plan):
    stops = list(
        dict.fromkeys(
            loc["name"]
            for loc in plan["locations"][1:]
            if loc["name"] != plan["locations"][0]["name"]
        )
    )
    focus = st.selectbox("Map view", [WHOLE_JOURNEY, *stops], key="map_focus")
    m = build_map(plan, focus=focus, color=TERRACOTTA)
    token = hashlib.sha256(
        repr((stops, focus, plan["legs"], plan["schedule"]["chosen"])).encode()
    ).hexdigest()[:12]
    st_folium(
        m,
        use_container_width=True,
        height=500,
        key=f"journey_map_{token}",
        returned_objects=[],
    )
    st.caption(
        "Red: city stops · Green: approximate sightseeing locations. Lines show inter-city travel, not local sightseeing routes."
    )
    locations = plan["schedule"]["chosen"]
    with st.expander("Sightseeing locations on Maps"):
        for city, sites in locations.items():
            if focus != WHOLE_JOURNEY and focus != city:
                continue
            for site in sites:
                status = "" if coordinates(site) else " · search link (no stored pin)"
                st.markdown(
                    f"[{escape(site['name'])}]({attraction_map_url(site)}){status}"
                )


if saved.get("uses_road_fallback"):
    st.warning(
        "Road routing is temporarily unavailable for part of this plan. "
        "We used a rough mainland estimate; confirm the actual road route and trip duration before travelling."
    )
difference = saved["budget"] - saved["total"]
if difference < 0:
    minimum_budget = ceil(saved["total"])
    required_increase = ceil(minimum_budget - saved["budget"])
    st.error(
        f"⚠️ **Your budget is insufficient.** Increase your budget by **{money(required_increase)}** "
        f"to at least **{money(minimum_budget)}** to cover this estimated trip. "
        "Alternatively, reduce your number of destinations or trip days and plan again. "
        "The proposed itinerary below is over budget, not a confirmed affordable plan."
    )
    st.header("Proposed journey (over budget)")
else:
    st.header("Your journey")
    st.success("Your estimated journey is within budget.")
a, b, c, d = st.columns(4)
a.metric("Estimated total", money(ceil(saved["total"])))
b.metric(
    "Budget remaining" if difference >= 0 else "Additional budget needed",
    money(max(0, int(difference)) if difference >= 0 else required_increase),
)
c.metric("Distance", f"{saved['distance']:,.0f} km")
d.metric("Travel time", f"{saved['hours']:.1f} h")
st.caption(
    ("Round-trip itinerary." if saved["return_home"] else "One-way itinerary.")
    + " Estimated travel times and costs; not a live booking or transport schedule. Edit your details and plan again to update the result."
)
days_tab, route_tab, budget_tab = st.tabs(
    ["Day-wise itinerary", "Route & map", "Budget breakdown"]
)
with days_tab:
    missing = saved["schedule"].get("missing_interests", [])
    if missing:
        st.info(
            "No matching scheduled visits for "
            + ", ".join(missing)
            + ". The catalogue, time or budget may be limited; we included available alternatives instead."
        )
    for index, day in enumerate(saved["schedule"]["days"], 1):
        with st.container(border=True):
            st.subheader(f"Day {index}")
            for event in day:
                icon = (
                    "🚆"
                    if event["kind"] == "travel"
                    else "📍"
                    if event["kind"] == "visit"
                    else "☀️"
                )
                if event["kind"] == "travel":
                    icon = next(
                        (
                            v
                            for k, v in MODE_ICON.items()
                            if event["detail"].startswith(k)
                        ),
                        "🚗",
                    )
                suffix = f" · {event['hours']:.1f} h" if event["hours"] else ""
                st.markdown(f"{icon} **{escape(event['title'])}**")
                st.caption(event["detail"] + suffix)
    st.caption(
        "Daily active planning window: 10 hours, except extended flight days. Attraction visit duration and transfers are estimated; "
        "meal and rest time is left outside the active window. Check site hours before visiting. Adventure sports require checking season, conditions, eligibility, fees and licensed operators."
    )
with route_tab:
    left, right = st.columns([1, 1.6])
    with left:
        st.subheader("Recommended transport")
        for leg in saved["legs"]:
            st.markdown(f"**{escape(leg['from_name'])} → {escape(leg['to_name'])}**")
            st.write(
                f"{MODE_ICON.get(leg['mode'].split(' via ')[0], '')} {leg['mode']} · {leg['hours']:.1f} h · {money(leg['cost'])}"
            )
            st.caption(leg["note"])
            st.divider()
    with right:
        route_map(saved)
        st.caption(
            "Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · "
            "Road-routing source: [OSRM](https://project-osrm.org/) · "
            "Geocoding: [Nominatim](https://operations.osmfoundation.org/policies/nominatim/)."
        )
with budget_tab:
    st.subheader("Estimated cost breakdown")
    df = pd.DataFrame(
        {
            "Category": list(saved["costs"]),
            "Estimated cost (₹)": list(saved["costs"].values()),
        }
    )
    st.bar_chart(df, x="Category", y="Estimated cost (₹)", color=TERRACOTTA)
    st.dataframe(df, hide_index=True, width="stretch")
    with st.expander("How we estimated expenses"):
        st.write(
            f"Accommodation: {saved['rooms']} room(s) × {saved['nights']} night(s) at about {money(RATES['Room'])} per room/night."
        )
        st.write(
            f"Food: about {money(RATES['Food'])} per person/day. Activities: at least {money(RATES['Activities'])} per person/day."
        )
        st.caption(
            "Indicative planning rates, not live quotes. The system estimates these automatically; no manual rates are required."
        )
