# Roam India

A budget-aware, multi-city India travel planner. Built with Python, Streamlit and MySQL. It uses classical AI search to select a visit order and suitable transport, prioritizes selected interests, checks whether each journey fits the requested days, and builds a day-wise itinerary. The traveller sees a simple magazine-style homepage and trip planner; the search algorithms work behind the scenes.

## Highlights

- 28 states and 8 union territories; 81 catalogue destinations, with 55 curated destinations and 66 attractions.
- MySQL relational database with foreign keys and parameterized queries. Stored city-centre coordinates for all 55 curated destinations avoid a network lookup for most trips.
- A* with a minimum-spanning-tree lower bound; automatic estimates for road, rail and air. Compare alternative routes by cost, time and balanced objectives.
- Optional one-way/round-trip planning, shared vehicle and room cost estimates, explicit budget shortfalls, and realistic daily active-time constraints.
- Zoomable inter-city and destination-focused maps with 24 sourced attraction pins, map-search links for every scheduled visit, a day-by-day schedule, and budget breakdown. No live fares are claimed.
- 63 automated tests (including 1,200 A*/UCS comparisons against exhaustive search), an offline example benchmark, and a simple GitHub Actions test workflow.

## Run locally

### If you already have the earlier MySQL version

1. Extract this complete release to a new folder. Keep the old project as a backup.
2. Copy your previous `.streamlit/secrets.toml` into the new `.streamlit` folder. Do not share this file or commit it.
3. In your existing MySQL connection, rerun **update_catalogue.sql** to add Corbyn’s Cove Beach, five adventure activities, and sourced sightseeing map points, then run **enrich_coordinates.sql**. It fills missing city coordinates and preserves existing records. It is safe to rerun. Expected: 79 destinations with coordinates, and 0 curated destinations missing coordinates. There is no need to recreate your database.
4. Open this folder in VS Code and run:

```powershell
python -m pip install -r requirements.txt
python database.py
python -m streamlit run main.py
```

### Fresh MySQL setup

Install MySQL Server and connect using MySQL Workbench or its command-line client. Execute the SQL files in this order:

1. `setup_mysql.sql` — creates and seeds the travel database.
2. `update_catalogue.sql` — adds attractions and transport access.
3. `enrich_coordinates.sql` — fills missing city-centre coordinates.

In PowerShell, copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and edit your local connection values privately. Then run the commands above. Use Python 3.12 (tested environment) or a compatible supported Python version.

## Try a journey

An example trip: Dehradun, Uttarakhand → Mussoorie and Rishikesh, 2 travellers, 3 days, ₹15,000 total, nature and sightseeing, shared rooms. Enable the round-trip checkbox if you want to return to Dehradun. Figures are estimates, not actual bookings, and may vary with available routing data.

## How it works

```mermaid
flowchart TD
  UI["Streamlit UI"] --> P["Trip planner"]
  P --> DB["MySQL catalogue"]
  P --> MAP["Location / road services"]
  P --> A["A* route search"]
  P --> S["Day-wise scheduler"]
  A --> S
  S --> R["Itinerary, route map, budget"]
```

The route-search state is the current city plus a bitmask of visited destinations. A* uses the least connection to an unvisited city plus a minimum spanning tree lower bound on remaining cities. In round-trip mode the final leg home contributes to the search's goal cost. The planner compares a small family of cost, time and balanced candidates, schedules attractions inside a 10-hour daily active window (long flights use a dedicated travel day), and chooses a time-feasible candidate with the budget in mind. This candidate strategy is transparent and practical, not a claim of globally optimal constrained travel scheduling.

In `examples/benchmark_routes.py`, a reproducible synthetic four-node example compares the original input order against A*, UCS and exhaustive search. A* finds cost 8,000 instead of 13,000 for the one-way example (38.5% reduction), and 15,000 instead of 20,000 for the round trip (25%). These are controlled test weights, **not live prices or a guaranteed saving**.

## Verify the project

```powershell
python -m unittest discover -s tests -v
python -m examples.benchmark_routes
python -m tests.mysql_integration
```

The offline suite uses controlled responses and a relational test fixture: no live API or database service is required. The final command reads the real MySQL catalogue after setup. See [QA report](docs/QA_REPORT.md) and [algorithm benchmark](docs/BENCHMARK_RESULT.txt).

## Code structure

| File | Purpose |
| --- | --- |
| `main.py`, `theme.py` | Magazine landing page, traveller form, itinerary and presentation |
| `planner.py` | Validates trip requirements and compares feasible candidate routes |
| `route_optimizer.py` | Original search algorithms, including A* and UCS |
| `schedule.py` | Day-wise attraction scheduling and travel windows |
| `database.py` | MySQL access, catalogue queries, private connection settings |
| `location_service.py`, `route_service.py` | Cached map-service calls, validated estimates, clearly labeled fallback |
| `agents.py` | Original AI classroom scoring helpers, including interest matching |
| `tests/` | Offline automated tests and a separate live MySQL check |
| `legacy/`, `examples/` | Earlier classroom implementations and reproducible algorithm examples |

## Before deployment

The existing public map endpoints are intended for low-volume educational use. **Do not publish an unrestricted app against them.** Read the [Nominatim usage policy](https://operations.osmfoundation.org/policies/nominatim/) (including its usage and attribution restrictions), [OSRM demo policy](https://github.com/Project-OSRM/osrm-backend/wiki/Demo-server) and [OpenStreetMap tile usage policy](https://operations.osmfoundation.org/policies/tiles/). We support configurable compatible geocoding/routing endpoints, cached lookups, and an offline-estimate demo mode to avoid those public API calls. A publicly deployed app also needs remotely reachable MySQL, protected credentials, proper provider configuration and a final live smoke test. Follow [the deployment checklist](docs/DEPLOYMENT.md).

## Limitations

This is a classical AI planning tool, not a trained ML model or a booking service. Costs and travel times are illustrative. Actual train/flight connectivity, attraction hours, entry charges and local traffic must be checked before travel. If road routing is unavailable, known mainland city pairs can receive a clearly labeled approximate distance/time estimate; explicit no-route responses and unsupported island/ferry routes are not fabricated. City coordinates are city centres; 24 attraction points are approximate, separately sourced, and not exact entrances. Other visits have a map search link instead of an invented pin. Local sightseeing transfers are estimated, not individually routed. The app is not a live reservation system.

## Data and credits

State inventory: [Election Commission of India](https://www.eci.gov.in/faq/1/6?hl=en-US) and [Ministry of Home Affairs](https://mha.gov.in/files/annual_reports_documents/AREnglish_24032026.pdf#page=80). Destination coordinates: [GeoNames](https://www.geonames.org/export/) India extract, 23 December 2026, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See `data/geonames_coordinates.csv` for city record IDs and `data/attraction_map_points.csv` for sightseeing coordinate sources. Existing coordinates are preserved; two ambiguous/unmatched non-curated places remain without stored coordinates. Attraction data is a starter catalogue. [Uttarakhand Tourism](https://www.uttarakhandtourism.gov.in/destination/rishikesh) documents Rishikesh rafting; the fee and visit duration are illustrative estimates, not verified prices, and visitors must confirm seasonal availability and a licensed operator. Sources for additional activities: [Himachal Tourism, Manali](https://himachaltourism.gov.in/destination/manali/), [Incredible India, Darjeeling](https://www.incredibleindia.gov.in/en/west-bengal/darjeeling/10-unmissable-adventures-in-darjeeling), [Colva Beach](https://www.incredibleindia.gov.in/en/goa/goa/colva-beach) and [Corbyn’s Cove](https://www.incredibleindia.gov.in/en/andaman-and-nicobar-islands/sri-vijaya-puram/corbyns-cove). Adventure sports are illustrative planning options, subject to real availability, eligibility, weather and licensed operators; fees and durations are not quotes. Other examples include [Corbyn’s Cove](https://www.incredibleindia.gov.in/en/andaman-and-nicobar-islands/sri-vijaya-puram/corbyns-cove), with an estimated visit duration, [Cellular Jail](https://www.incredibleindia.gov.in/en/andaman-and-nicobar-islands/sri-vijaya-puram/cellular-jail), [Brahma Sarovar](https://www.incredibleindia.gov.in/en/haryana/kurukshetra/brahma-sarovar), and [Chitrakote Falls](https://www.incredibleindia.gov.in/en/chhattisgarh/jagdalpur/chitrakote-waterfalls). Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Photograph and font license credits: [assets/CREDITS.md](assets/CREDITS.md).

