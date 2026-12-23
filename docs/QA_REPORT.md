# Release QA report — 23 December 2026

## Scope and results

**Final offline run: 63 tests passed (including 1,200 seeded search-oracle comparisons and 100 randomized schedule-conservation cases).**

| Area | Verification |
| --- | --- |
| Algorithm correctness | 1,200 deterministic comparisons against brute-force search on small directed graphs (cost/time, open/round-trip, including sparse/unreachable cases) |
| Search behavior | A*, UCS, BFS, DFS and Greedy paths; ties and nonfinite/negative/malformed edges; return leg participates in the objective |
| Database | Seed and migration executed twice in a test-only relational fixture, foreign-key integrity, 36 regions, 81 destinations, 55 curated places, 66 attractions, 81 transport profiles, 79 city-centre coordinates, 24 mapped attractions |
| Actual MySQL | Verified on MySQL 8.0.45: 36 regions, 81 destinations, 66 attractions, 79 stored city coordinates, 24 mapped attractions; Python connection confirmed. |
| User journeys | Blank/unknown/duplicate origin/destination, range validation, one/multiple cities, exact/low budget, grouped taxi/room costs, round trips, impossible day counts, attraction interests; real Rishikesh catalogue and Streamlit preference switching; unmatched-interest notice |
| Scheduling | 10-hour active window, dedicated extended flight days, unsplit ordinary travel legs, Andaman beach regression, travel windows conserved, fixed return on final planned day, optional entry fees respect remaining budget allowance |
| Transport | Lucknow/LKO to Andaman via known mainland gateway, prohibited cross-water road/rail and unmodelled ferry; public routing timeouts and explicit no-route handled distinctly; no-provider public-demo mode verified |
| APIs | Invalid payloads, out-of-country geocoding, empty data, timeouts, nonfinite rates, invalid coordinates, labeled fallback for known mainland journeys only |
| Streamlit | Four native homepage images, one main CTA, state filtering, preserved selections when more states selected, invalidated stale plan, MySQL connection error, under/over-budget result and round trip. AppTest uses controlled provider responses. |
| Security | Parameterized SQL, credentials outside repository, friendly DB errors, optional remote TLS CA verification, no user secret file in release |
| Code quality | Python syntax and Ruff error/undefined-name checks pass; automated offline test workflow included |

| Map | Sourced attraction pins only, destination focus, route geometry included in bounds, search links for unlocated visits |

## Reproducible evidence

Run `python -m unittest discover -s tests -v` and `python -m examples.benchmark_routes` from the project root. See the committed text logs in this folder.

The 4-node benchmark uses controlled example weights. The one-way original order costs 13,000 while A*, UCS, and exhaustive search find 8,000; round-trip costs 20,000 vs 15,000. These are technical test values, not current real fares. See BENCHMARK_RESULT.txt.

## Live checks and honest limitations

Earlier in the day the actual Nominatim geocoding and OSRM Dehradun–Jaipur route returned data (517.06 km / 368.5 min in that particular query). During final QA both public endpoints later became unavailable in this cloud environment. This is precisely why the release adds GeoNames-sourced catalogue coordinates, dependency-injection-style tests, and a clearly labeled conservative mainland estimate for road-provider errors. An explicit no-route result is not replaced with a made-up road route. Live external availability cannot be certified.

Offline tests emulate the MySQL query interface with a local test fixture; they do not prove the actual network connection to the owner's database or a deployed database. The owner should run `python -m tests.mysql_integration` and check one ordinary and one round-trip journey after importing the coordinate migration.

No booking, weather, hotel availability, actual railway schedule or ticket fare API is integrated. Attraction visit durations and per-day allowances are planning assumptions. The original sample public geocoder/router require adherence to provider usage policies for public deployment. Check the deployment checklist before making the app accessible to recruiters.

## Final manual smoke checklist

- Open the landing page; verify the four photos are visible, not cropped, and only one primary CTA appears.
- Plan a normal 3-day journey, then retry with 1 day and several distant places; confirm an infeasibility warning.
- Try a ₹500 budget; confirm the explicit required increase and minimum budget.
- Enable return to starting point; verify return leg, transport cost, and route end.
- Try LKO to Sri Vijaya Puram (Andaman); confirm an indicative connecting flight, never road/rail across water.
- Check deployed secrets and provider configuration; never publish a root password or local database.

