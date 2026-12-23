"""Explainable daily scheduling for a small, classical-AI travel planner."""

from math import ceil, isfinite

DAY_HOURS = 10.0  # active planning window; rest/meals remain outside the window
INTERESTS = {
    "Nature": "nature",
    "Adventure": "adventure",
    "History": "history",
    "Spirituality": "spiritual",
    "Sightseeing": "sightseeing",
}


def visit_hours(attraction):
    # Catalogue duration can be unknown; use a documented estimate + local transfer.
    try:
        raw = attraction.get("visit_time")
        value = float(raw) if raw is not None else 1.5
        if not isfinite(value) or value <= 0:
            value = 1.5
    except (TypeError, ValueError):
        value = 1.5
    return max(0.5, value) + 0.5


def entry_fee(attraction):
    try:
        value = float(attraction.get("entry_fee") or 0)
        return value if isfinite(value) and value >= 0 else 0.0
    except (ValueError, TypeError):
        return 0.0


def timeline(legs, chosen):
    events = []
    for index, leg in enumerate(legs):
        events.append(
            {
                "kind": "travel",
                "title": f"{leg['from_name']} → {leg['to_name']}",
                "detail": leg["mode"],
                "hours": float(leg["hours"]),
                "leg_index": index,
            }
        )
        for attraction in chosen.get(leg["to_name"], []):
            events.append(
                {
                    "kind": "visit",
                    "title": attraction["name"],
                    "detail": leg["to_name"],
                    "hours": visit_hours(attraction),
                }
            )
    return events


def allocate_days(events):
    """Keep all events in chronological order, within the active-time limit, except a dedicated extended flight day."""
    days = []
    remaining = DAY_HOURS
    current = []

    def next_day():
        nonlocal remaining, current
        if current:
            days.append(current)
        current = []
        remaining = DAY_HOURS

    for event in events:
        duration = float(event["hours"])
        if not isfinite(duration) or not 0 <= duration <= 300:
            raise ValueError("Invalid event duration.")
        if event["kind"] == "visit":
            if duration > DAY_HOURS:
                raise ValueError("An attraction needs more than a full active day.")
            if duration > remaining + 1e-8:
                next_day()
            current.append(event)
            remaining -= duration
            continue
        # A journey that fits inside a day is indivisible. Move it to the
        # next day instead of inventing a 24-minute flight continuation.
        # A longer air connection takes one dedicated travel day; it is an
        # indicative window, not separate booked flights or overnight stops.
        if duration <= DAY_HOURS or event["detail"].startswith("Flight"):
            if duration > remaining + 1e-8 and current:
                next_day()
            detail = event["detail"]
            if duration > DAY_HOURS:
                detail += " · extended travel day; verify actual flight connections"
            current.append({**event, "detail": detail})
            remaining -= duration
            if duration > DAY_HOURS:
                next_day()
            continue

        # Multi-day surface travel requires actual breaks/overnight stops.
        # Start on a fresh day and distribute the window across full days,
        # rather than leave a tiny leftover journey the next morning.
        if current:
            next_day()
        parts = ceil(duration / DAY_HOURS)
        for part in range(parts):
            hours = duration / parts
            current.append(
                {
                    **event,
                    "detail": f"{event['detail']} · travel window {part + 1}/{parts}; confirm rest/overnight stops",
                    "hours": hours,
                }
            )
            remaining -= hours
            if part < parts - 1:
                next_day()
    next_day()
    return days


def build_schedule(
    legs,
    attractions_by_city,
    interests,
    max_days,
    return_home=False,
    entry_budget_per_person=None,
):
    """Visit at least one suitable attraction per destination; add extras if they fit."""
    if not legs or max_days < 1:
        return None, 1
    categories = {INTERESTS[i] for i in interests if i in INTERESTS}
    ranked = {}
    for city, attractions in attractions_by_city.items():
        valid = [a for a in attractions if visit_hours(a) <= DAY_HOURS]
        if not valid:
            return None, max_days + 1
        ranked[city] = sorted(
            valid,
            key=lambda a: (
                a["category"] not in categories if categories else False,
                entry_fee(a),
                visit_hours(a),
                a["name"],
            ),
        )
    chosen = {city: rows[:1] for city, rows in ranked.items()}
    base = allocate_days(timeline(legs, chosen))
    required = len(base)
    # If preferred visits make the journey too long, try the shortest attraction
    # in each city rather than falsely rejecting the entire trip.
    if required > max_days:
        shorter = {
            city: [min(rows, key=lambda a: (visit_hours(a), entry_fee(a), a["name"]))]
            for city, rows in ranked.items()
        }
        trial = allocate_days(timeline(legs, shorter))
        if len(trial) < required:
            chosen = shorter
            base = trial
            required = len(trial)
    if required > max_days:
        return None, required

    def fee_total():
        return sum(entry_fee(a) for items in chosen.values() for a in items)

    # Optional attractions must not turn an otherwise affordable plan over budget.
    # Mandatory attractions may exceed it; the planner will report the shortfall.
    fee_limit = (
        None
        if entry_budget_per_person is None
        else max(entry_budget_per_person, fee_total())
    )
    for city, rows in ranked.items():
        for candidate in rows:
            if candidate in chosen[city]:
                continue
            # Don't fill a spiritual/nature/heritage itinerary with unrelated
            # paid activities merely because there is spare time and money.
            if (
                categories
                and candidate["category"] not in categories
                and entry_fee(candidate) > 0
            ):
                continue
            if (
                fee_limit is not None
                and fee_total() + entry_fee(candidate) > fee_limit + 1e-8
            ):
                continue
            chosen[city].append(candidate)
            trial = allocate_days(timeline(legs, chosen))
            if len(trial) > max_days:
                chosen[city].pop()
            else:
                base = trial

    extra = max_days - len(base)
    if return_home and extra > 0:
        # Allocate remaining free time at the final destination, before going home.
        closing_index = len(legs) - 1
        free = [
            {
                "kind": "free",
                "title": "Free time to explore at your own pace",
                "detail": legs[-1]["from_name"],
                "hours": 0.0,
            }
        ]
        for day_index, events in enumerate(base):
            found = next(
                (
                    i
                    for i, event in enumerate(events)
                    if event.get("leg_index") == closing_index
                ),
                None,
            )
            if found is not None:
                before = events[:found]
                closing = events[found:]
                if before:
                    base = (
                        base[:day_index]
                        + [before]
                        + [free[:] for _ in range(extra - 1)]
                        + [closing]
                        + base[day_index + 1 :]
                    )
                else:
                    base = (
                        base[:day_index]
                        + [free[:] for _ in range(extra)]
                        + base[day_index:]
                    )
                break
    else:
        while len(base) < max_days:
            base.append(
                [
                    {
                        "kind": "free",
                        "title": "Free time to explore at your own pace",
                        "detail": legs[-1]["to_name"],
                        "hours": 0.0,
                    }
                ]
            )
    matched = {a["category"] for items in chosen.values() for a in items}
    missing_interests = [i for i in interests if INTERESTS.get(i) not in matched]
    return {
        "days": base,
        "chosen": chosen,
        "missing_interests": missing_interests,
    }, required
