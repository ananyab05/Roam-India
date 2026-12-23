"""Reproducible evidence for A*: synthetic test weights, never real fare claims.

Run: python -m examples.benchmark_routes
"""

from itertools import permutations
from route_optimizer import optimize_visit_order

cities = ["Start", "A", "B", "C"]
weights = {
    ("Start", "A"): 8000,
    ("Start", "B"): 2000,
    ("Start", "C"): 7000,
    ("A", "B"): 2000,
    ("A", "C"): 4000,
    ("B", "C"): 3000,
}
legs = {
    (a, b): [{"cost": cost, "hours": cost / 1000, "distance_km": 100, "mode": "Demo"}]
    for (u, v), cost in weights.items()
    for a, b in ((u, v), (v, u))
}
locations = [{"name": name} for name in cities]


def cost(path):
    return sum(legs[a, b][0]["cost"] for a, b in zip(path, path[1:]))


def benchmark():
    for roundtrip in (False, True):
        input_path = cities + [cities[0]] if roundtrip else cities
        baseline = cost(input_path)
        oracle = min(
            cost([cities[0], *order] + ([cities[0]] if roundtrip else []))
            for order in permutations(cities[1:])
        )
        a = optimize_visit_order(locations, legs, "A*", "cost", roundtrip)
        u = optimize_visit_order(locations, legs, "UCS", "cost", roundtrip)
        assert a["total_cost"] == u["total_cost"] == oracle
        print("Round trip" if roundtrip else "One way")
        print(f"  Original order cost: {baseline:,.0f}")
        print(f"  Optimized path: {' -> '.join(a['path'])}")
        print(f"  A* / UCS / brute-force cost: {oracle:,.0f}")
        print(
            f"  Reduction from original order: {(baseline - oracle) / baseline * 100:.1f}%"
        )
        print(
            f"  States expanded (includes goal): A* {a['states_expanded']}, UCS {u['states_expanded']}"
        )
        print()
    print(
        "Illustrative synthetic weights; not current fares or a guarantee for arbitrary trips."
    )


if __name__ == "__main__":
    benchmark()
