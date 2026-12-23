"""Exact small-graph oracle, deterministic regressions and malformed inputs."""

import itertools, math, random, unittest
from route_optimizer import optimize_visit_order


def edge(cost, hours=None, mode="Taxi"):
    return {
        "cost": cost,
        "hours": cost if hours is None else hours,
        "distance_km": 1,
        "mode": mode,
    }


def brute(names, pairs, metric, roundtrip):
    best = math.inf
    for order in itertools.permutations(names[1:]):
        path = [names[0], *order]
        if roundtrip:
            path.append(names[0])
        total = 0
        for a, b in zip(path, path[1:]):
            choices = pairs.get((a, b), [])
            if not choices:
                total = math.inf
                break
            total += min(o[metric] for o in choices)
        best = min(best, total)
    return best


class RouteOptimizerTests(unittest.TestCase):
    def test_demo_algorithms(self):
        names = ["S", "A", "B"]
        locations = [{"name": n} for n in names]
        pairs = {(a, b): [edge(2)] for a, b in itertools.permutations(names, 2)}
        for alg in ("BFS", "DFS", "Greedy", "UCS", "A*"):
            with self.subTest(algorithm=alg):
                r = optimize_visit_order(locations, pairs, alg)
                self.assertEqual(r["path"][0], "S")
                self.assertEqual(set(r["path"]), set(names))
                self.assertEqual(len(r["legs"]), 2)
                self.assertGreaterEqual(r["states_generated"], r["states_expanded"])

    def test_roundtrip_counterexample(self):
        names = ["S", "A", "B", "C"]
        loc = [{"name": n} for n in names]
        weights = {
            ("S", "A"): 1,
            ("A", "B"): 1,
            ("B", "C"): 1,
            ("C", "S"): 5,
            ("S", "B"): 2,
            ("A", "C"): 2,
        }
        pairs = {
            (a, b): [edge(v)]
            for (left, right), v in weights.items()
            for a, b in ((left, right), (right, left))
        }
        for algo in ("A*", "UCS"):
            self.assertEqual(optimize_visit_order(loc, pairs, algo)["total_cost"], 3)
            result = optimize_visit_order(loc, pairs, algo, return_to_start=True)
            self.assertEqual(result["total_cost"], 6)
            self.assertEqual(result["path"][0], result["path"][-1])

    def test_reject_malformed_edges(self):
        loc = [{"name": "S"}, {"name": "A"}]
        pairs = {
            ("S", "A"): [
                edge(float("nan")),
                edge(float("inf")),
                edge(-5),
                {"cost": 0},
                edge(1, -4),
                None,
                edge(12, 3),
            ]
        }
        self.assertEqual(optimize_visit_order(loc, pairs)["total_cost"], 12)
        with self.assertRaises(ValueError):
            optimize_visit_order(loc, {("S", "A"): [edge(float("inf"))]})
        with self.assertRaises(ValueError):
            optimize_visit_order(loc, pairs, return_to_start=True)

    def test_validate_locations(self):
        for loc in (
            [],
            [{"name": "S"}],
            [{"name": "S"}, {"name": " s "}],
            [{"name": None}, {"name": "A"}],
            [{"name": "S"}, {}],
        ):
            with self.subTest(loc=loc), self.assertRaises(ValueError):
                optimize_visit_order(loc, {})
        with self.assertRaises(ValueError):
            optimize_visit_order([{"name": "S"}, {"name": "A"}], {}, metric="bad")
        with self.assertRaises(ValueError):
            optimize_visit_order([{"name": "S"}, {"name": "A"}], {}, algorithm="bad")

    def test_zero_cost_ties(self):
        loc = [{"name": "S"}, {"name": "A"}]
        pairs = {("S", "A"): [edge(0, 4), edge(0, 2)]}
        self.assertEqual(optimize_visit_order(loc, pairs)["total_hours"], 2)

    def test_random_directed_graphs_match_exact_oracle(self):
        rng = random.Random(20261223)
        comparisons = 0
        for size in range(2, 7):
            for trial in range(30):
                names = [str(i) for i in range(size)]
                loc = [{"name": n} for n in names]
                pairs = {
                    (a, b): [
                        edge(rng.randint(0, 50), rng.randint(1, 20), str(k))
                        for k in range(2)
                    ]
                    for a, b in itertools.permutations(names, 2)
                    if rng.random() > 0.18
                }
                for metric in ("cost", "hours"):
                    for roundtrip in (False, True):
                        expected = brute(names, pairs, metric, roundtrip)
                        for algorithm in ("A*", "UCS"):
                            comparisons += 1
                            with self.subTest(
                                size=size,
                                trial=trial,
                                metric=metric,
                                roundtrip=roundtrip,
                                algorithm=algorithm,
                            ):
                                if expected == math.inf:
                                    with self.assertRaises(ValueError):
                                        optimize_visit_order(
                                            loc, pairs, algorithm, metric, roundtrip
                                        )
                                else:
                                    r = optimize_visit_order(
                                        loc, pairs, algorithm, metric, roundtrip
                                    )
                                    self.assertEqual(r["optimized_value"], expected)
                                    self.assertEqual(r["path"][0], names[0])
                                    self.assertEqual(
                                        len(r["legs"]), size - 1 + roundtrip
                                    )
                                    self.assertEqual(set(r["path"]), set(names))
                                    if roundtrip:
                                        self.assertEqual(r["path"][-1], names[0])
        self.assertEqual(comparisons, 1200)
