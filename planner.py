"""Traveller-friendly backend: choose transport, route and itinerary automatically."""

from math import ceil, hypot, isfinite
from location_service import find_location
from route_service import (
    get_driving_route,
    estimate_nonroad_route,
    estimate_road_fallback,
)
from route_optimizer import optimize_visit_order
from agents import calculate_preference_score
from database import list_destinations, list_attractions, list_transport_access
from schedule import build_schedule, DAY_HOURS, entry_fee, INTERESTS

# Deliberately simple indicative rates, not a booking feed.
RATES = {
    "Taxi": 18.0,
    "Train": 1.8,
    "Flight": 5.5,
    "Room": 1500.0,
    "Food": 500.0,
    "Activities": 300.0,
}
ANDAMAN_GATEWAYS = {"Chennai", "Kolkata"}  # conservative example gateway set
ORIGIN_ALIASES = {
    "lko": "Lucknow, Uttar Pradesh",
    "del": "New Delhi, Delhi",
    "bom": "Mumbai, Maharashtra",
    "ccu": "Kolkata, West Bengal",
    "maa": "Chennai, Tamil Nadu",
    "ixz": "Sri Vijaya Puram, Andaman and Nicobar Islands",
    "port blair": "Sri Vijaya Puram, Andaman and Nicobar Islands",
    "delhi": "New Delhi, Delhi",
    "bangalore": "Bengaluru, Karnataka",
    "bombay": "Mumbai, Maharashtra",
    "calcutta": "Kolkata, West Bengal",
    "cochin": "Kochi, Kerala",
    "madras": "Chennai, Tamil Nadu",
    "pondicherry": "Puducherry, Puducherry",
    "vizag": "Visakhapatnam, Andhra Pradesh",
}
MODE_ICON = {"Car": "🚗", "Taxi": "🚕", "Train": "🚆", "Flight": "✈️"}


class PlanningError(ValueError):
    pass


def label(row):
    return f"{row['name']}, {row['state']}"


def normalize(value):
    return (
        ", ".join(" ".join(part.split()) for part in str(value).split(","))
        .strip()
        .casefold()
    )


def valid_coords(lat, lon):
    try:
        lat, lon = float(lat), float(lon)
        return (
            isfinite(lat) and isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180
        )
    except (TypeError, ValueError):
        return False


def resolve_location(query, catalogue, access):
    key = normalize(query)
    query = ORIGIN_ALIASES.get(key, query.strip())
    key = normalize(query)
    match = next((r for r in catalogue if normalize(label(r)) == key), None)
    if not match:
        names = [r for r in catalogue if normalize(r["name"]) == key]
        if len(names) == 1:
            match = names[0]
    if match and valid_coords(match.get("latitude"), match.get("longitude")):
        result = {
            "name": label(match),
            "latitude": float(match["latitude"]),
            "longitude": float(match["longitude"]),
        }
    else:
        result = find_location(label(match) if match else query)
    if not result or not valid_coords(result.get("latitude"), result.get("longitude")):
        return None
    # Free-text input might resolve to an existing catalogue city. Recover its
    # transport access from an exact city and state match, not a substring guess.
    if not match:
        city_hint = normalize(result.get("city_hint") or result["name"].split(",")[0])
        state_hint = normalize(result.get("state_hint") or "")
        matches = [
            r
            for r in catalogue
            if normalize(r["name"]) == city_hint
            and (not state_hint or normalize(r["state"]) == state_hint)
        ]
        if len(matches) == 1:
            match = matches[0]
    if match:
        profile = access.get(match["id"], {})
        return {
            **result,
            "name": label(match),
            "city": match["name"],
            "state": match["state"],
            "destination_id": match["id"],
            "region": profile.get("road_region", "mainland"),
            "rail_access": bool(profile.get("rail_access")),
            "airport_access": bool(profile.get("airport_access")),
        }
    # Uncatalogued origins: do not assume railway or airport access.
    name = result["name"].casefold()
    region = (
        "andaman"
        if "andaman" in name
        else "lakshadweep"
        if "lakshadweep" in name
        else "mainland"
    )
    return {
        **result,
        "city": result["name"].split(",")[0],
        "region": region,
        "rail_access": False,
        "airport_access": False,
    }


def transport_options(a, b, travellers, gateways=()):
    options = []

    def add(
        mode, distance, hours, group_cost, coords, note, via_points=None, fallback=False
    ):
        if (
            all(isfinite(float(v)) for v in (distance, hours, group_cost))
            and 0 < distance <= 15000
            and 0 < hours <= 300
            and 0 <= group_cost <= 100000000
        ):
            options.append(
                dict(
                    from_name=a["name"],
                    to_name=b["name"],
                    mode=mode,
                    distance_km=float(distance),
                    hours=float(hours),
                    cost=float(group_cost),
                    coordinates=coords,
                    note=note,
                    via_points=via_points or [],
                    fallback=fallback,
                )
            )

    # Never model a road or railway leg between an island and the mainland.
    if a["region"] == b["region"]:
        try:
            road = get_driving_route(a, b)
            if road:
                distance = float(road["distance_km"])
                hours = float(road["duration_minutes"]) / 60
                vehicles = ceil(travellers / 4)
                # Shared vehicle pricing; no assumption that a traveller owns a car.
                add(
                    "Taxi",
                    distance,
                    hours,
                    distance * RATES["Taxi"] * vehicles,
                    road.get("coordinates", []),
                    f"Estimated shared taxi ({vehicles} vehicle(s), up to 4 people each); not a live fare.",
                )
        except (RuntimeError, ValueError, TypeError, KeyError):
            # A provider error is not evidence of a road connection. Offer a clearly
            # labeled rough estimate ONLY for known mainland cities; never bridge
            # water, unknown places or an explicit NoRoute response.
            if (
                a["region"] == b["region"] == "mainland"
                and a.get("destination_id")
                and b.get("destination_id")
            ):
                rough = estimate_road_fallback(a, b)
                distance = rough["distance_km"]
                hours = rough["duration_minutes"] / 60
                vehicles = ceil(travellers / 4)
                add(
                    "Taxi estimate",
                    distance,
                    hours,
                    distance * RATES["Taxi"] * vehicles,
                    [],
                    "Road service unavailable. Rough mainland distance/time estimate, not a verified driving route or fare.",
                    fallback=True,
                )
    mainland = a["region"] == b["region"] == "mainland"
    if mainland and a["rail_access"] and b["rail_access"]:
        e = estimate_nonroad_route(a, b, "Train", train_rate=RATES["Train"])
        add(
            "Train",
            e["distance_km"],
            e["duration_hours"],
            e["estimated_cost"] * travellers,
            [],
            "Indicative rail journey between rail-access cities; check connections and fares.",
        )
    can_fly = a["airport_access"] and b["airport_access"]
    if can_fly and mainland:
        e = estimate_nonroad_route(a, b, "Flight", flight_rate=RATES["Flight"])
        if e["distance_km"] >= 150:
            add(
                "Flight",
                e["distance_km"],
                e["duration_hours"],
                e["estimated_cost"] * travellers,
                [],
                "Indicative air journey between airport cities; schedule, connections and fares are not live.",
            )
    elif can_fly and {a["region"], b["region"]} == {"mainland", "andaman"}:
        mainland_city = a if a["region"] == "mainland" else b
        if mainland_city["city"] in ANDAMAN_GATEWAYS:
            e = estimate_nonroad_route(a, b, "Flight", flight_rate=RATES["Flight"])
            add(
                "Flight",
                e["distance_km"],
                e["duration_hours"],
                e["estimated_cost"] * travellers,
                [],
                "Indicative flight from a known mainland gateway; verify actual service and fare.",
            )
        else:
            for gateway in gateways:
                if (
                    not gateway.get("airport_access")
                    or gateway["city"] not in ANDAMAN_GATEWAYS
                ):
                    continue
                first = estimate_nonroad_route(
                    a, gateway, "Flight", flight_rate=RATES["Flight"]
                )
                second = estimate_nonroad_route(
                    gateway, b, "Flight", flight_rate=RATES["Flight"]
                )
                distance = first["distance_km"] + second["distance_km"]
                hours = first["duration_hours"] + second["duration_hours"]
                cost = (first["estimated_cost"] + second["estimated_cost"]) * travellers
                add(
                    f"Flight via {gateway['city']}",
                    distance,
                    hours,
                    cost,
                    [],
                    f"Estimated connecting journey via {gateway['city']} using two flight estimates; "
                    "actual connections, layovers and fares must be checked.",
                    via_points=[(gateway["latitude"], gateway["longitude"])],
                )
    return options


def candidates(locations, pairs, transport_budget, days, return_home=False):
    """Generate diverse A* candidates, avoiding a false claim of constrained optimality."""
    found = {}
    objectives = [("cost", None), ("hours", None)] + [
        ("balanced", weight) for weight in (0.15, 0.5, 1.0, 2.0, 5.0)
    ]
    for objective, weight in objectives:
        if objective == "balanced":
            # Normalize cost and time before trying a few different tradeoffs.
            matrix = {
                pair: [
                    {
                        **o,
                        "actual_cost": o["cost"],
                        "cost": o["cost"] / max(1000, transport_budget)
                        + weight * o["hours"] / max(1, days * DAY_HOURS),
                    }
                    for o in options
                ]
                for pair, options in pairs.items()
            }
            metric = "cost"
        else:
            matrix = pairs
            metric = objective
        try:
            result = optimize_visit_order(
                locations,
                matrix,
                algorithm="A*",
                metric=metric,
                return_to_start=return_home,
            )
        except ValueError:
            continue
        legs = [{**o, "cost": o.get("actual_cost", o["cost"])} for o in result["legs"]]
        key = tuple((o["from_name"], o["to_name"], o["mode"]) for o in legs)
        found[key] = legs
    return list(found.values())


def validate_trip(
    origin, destinations, travellers, days, budget, shared_room, interests, return_home
):
    if not isinstance(origin, str) or not origin.strip() or len(origin) > 160:
        raise PlanningError("Enter a valid starting city in India.")
    if (
        not isinstance(destinations, (list, tuple))
        or not destinations
        or not all(
            isinstance(d, str) and d.strip() and len(d) <= 160 for d in destinations
        )
    ):
        raise PlanningError("Choose at least one valid destination.")
    unique = list(dict.fromkeys(normalize(d) for d in destinations))
    if len(unique) > 6:
        raise PlanningError("Choose up to six destinations in one trip.")
    for value, maximum, name in [
        (travellers, 20, "travellers"),
        (days, 30, "trip days"),
    ]:
        if (
            isinstance(value, bool)
            or not isinstance(value, int)
            or not 1 <= value <= maximum
        ):
            raise PlanningError(f"Enter 1–{maximum} {name}.")
    if (
        not isinstance(budget, (int, float))
        or isinstance(budget, bool)
        or not 0 < budget <= 10000000
        or not isfinite(budget)
    ):
        raise PlanningError("Enter a positive total budget up to ₹1 crore.")
    if not isinstance(shared_room, bool) or not isinstance(return_home, bool):
        raise PlanningError("Choose a valid accommodation and return-trip option.")
    if not isinstance(interests, (list, tuple)) or any(
        not isinstance(i, str) or i not in INTERESTS for i in interests
    ):
        raise PlanningError("Choose valid optional interests.")
    # Preserve labels, remove repeated case/spacing-equivalent entries.
    seen = set()
    clean = []
    for d in destinations:
        key = normalize(d)
        if key not in seen:
            clean.append(d)
            seen.add(key)
    return clean


def plan_trip(
    origin,
    destinations,
    travellers,
    days,
    budget,
    shared_room,
    interests,
    progress=lambda _: None,
    return_home=False,
):
    destinations = validate_trip(
        origin,
        destinations,
        travellers,
        days,
        budget,
        shared_room,
        interests,
        return_home,
    )
    catalogue = list_destinations()
    access = list_transport_access()
    start = resolve_location(origin, catalogue, access)
    if not start:
        raise PlanningError(
            "Starting city not found. Enter the city and state in India."
        )
    locations = [start]
    seen = {normalize(start["name"])}
    for query in destinations:
        loc = resolve_location(query, catalogue, access)
        if not loc:
            raise PlanningError(
                f"Couldn't resolve {query}. Check the internet connection and try again."
            )
        if not loc.get("destination_id"):
            raise PlanningError(f"{query} isn't in the curated destination catalogue.")
        if normalize(loc["name"]) in seen or any(
            hypot(
                loc["latitude"] - prior["latitude"],
                loc["longitude"] - prior["longitude"],
            )
            < 0.0001
            for prior in locations
        ):
            continue
        seen.add(normalize(loc["name"]))
        locations.append(loc)
    if len(locations) < 2:
        raise PlanningError("Choose a destination different from the starting point.")
    by_name = {loc["name"]: loc for loc in locations}
    ids = [loc["destination_id"] for loc in locations[1:] if "destination_id" in loc]
    attractions = list_attractions(ids)
    attractions_by_city = {
        loc["name"]: [
            a
            for a in attractions
            if a["city"] == loc.get("city") and a["state"] == loc.get("state")
        ]
        for loc in locations[1:]
    }
    if any(not a for a in attractions_by_city.values()):
        raise PlanningError(
            "An attraction catalogue is missing for a selected destination. Choose a different place."
        )

    rooms = ceil(travellers / 2) if shared_room else travellers
    nights = max(0, days - 1)
    hotel = nights * rooms * RATES["Room"]
    food = travellers * days * RATES["Food"]
    base_activities = travellers * days * RATES["Activities"]
    transport_budget = budget - hotel - food - base_activities
    gateways = []
    if any(loc["region"] == "andaman" for loc in locations) and any(
        loc["region"] == "mainland"
        and loc["airport_access"]
        and loc["city"] not in ANDAMAN_GATEWAYS
        for loc in locations
    ):
        for row in catalogue:
            if row["name"] in ANDAMAN_GATEWAYS:
                try:
                    gateway = resolve_location(label(row), catalogue, access)
                except RuntimeError:
                    continue
                if gateway:
                    gateways.append(gateway)
    pairs = {}
    n = len(locations)
    total_pairs = n * (n - 1) // 2
    count = 0
    for i in range(n):
        for j in range(i + 1, n):
            a, b = locations[i], locations[j]
            options = transport_options(a, b, travellers, gateways)
            if options:
                pairs[a["name"], b["name"]] = options
                # Symmetric preliminary estimates, not directional live schedules.
                pairs[b["name"], a["name"]] = [
                    {
                        **o,
                        "from_name": b["name"],
                        "to_name": a["name"],
                        "coordinates": list(reversed(o["coordinates"])),
                        "via_points": list(reversed(o.get("via_points", []))),
                    }
                    for o in options
                ]
            count += 1
            progress(count / total_pairs)

    routes = candidates(locations, pairs, transport_budget, days, return_home)
    if not routes:
        raise PlanningError(
            "No supported travel connection was found for all selected places. "
            "Try a mainland gateway city or check transport availability. Ferry routes are not modelled."
        )
    feasible = []
    minimum_days = []
    for legs in routes:
        transport = sum(o["cost"] for o in legs)
        hours = sum(o["hours"] for o in legs)
        entry_budget = (
            max(base_activities, budget - transport - hotel - food) / travellers
        )
        schedule, required = build_schedule(
            legs,
            attractions_by_city,
            interests,
            days,
            return_home=return_home,
            entry_budget_per_person=entry_budget,
        )
        minimum_days.append(required)
        if schedule is None:
            continue
        chosen = [a for items in schedule["chosen"].values() for a in items]
        known_fees = sum(entry_fee(a) for a in chosen) * travellers
        activities = max(base_activities, known_fees)
        total = transport + hotel + food + activities
        feasible.append(
            dict(
                legs=legs,
                schedule=schedule,
                total=total,
                hours=hours,
                costs={
                    "Transport": transport,
                    "Accommodation": hotel,
                    "Food": food,
                    "Activities": activities,
                },
                preference_score=calculate_preference_score(chosen, interests),
            )
        )
    if not feasible:
        raise PlanningError(
            f"No itinerary fits {days} day(s) with time for travel and sightseeing. "
            f"Try at least {min(minimum_days)} days based on the routes checked, or remove a destination."
        )
    # Prefer an affordable candidate; choose the cheapest time-feasible one with time as a tie breaker.
    # The shortlist includes A* cost/time/balanced searches, so it is not a global constrained optimum claim.
    within = [p for p in feasible if p["total"] <= budget]
    best = min(
        within or feasible,
        key=lambda p: (p["total"], -p["preference_score"], p["hours"]),
    )
    legs = best["legs"]
    ordered = [start] + [by_name[leg["to_name"]] for leg in legs]
    return {
        **best,
        "locations": ordered,
        "budget": budget,
        "distance": sum(o["distance_km"] for o in legs),
        "uses_road_fallback": any(leg.get("fallback") for leg in legs),
        "travellers": travellers,
        "days": days,
        "rooms": rooms,
        "nights": nights,
        "attractions": attractions,
        "interests": interests,
        "return_home": return_home,
    }
