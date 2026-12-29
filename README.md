# Roam India

Roam India is a travel planner that helps you plan multi-city trips across India based on your budget, available days and interests.

I started this as a college AI project to explore how search algorithms can be used in real-world trip planning.

**[Live demo](https://roam-india-ananya.streamlit.app/)**

## Features

- 81 destinations across 28 states and 8 union territories, including 55 curated destinations and 66 attractions.
- A* search for route optimization.
- Day-wise itineraries with attraction recommendations based on interests.
- One-way and round-trip planning with automatic transport recommendations.
- Estimated expenses for transport, accommodation, food and activities, with warnings for insufficient budget or travel days.
- Interactive maps with city stops, 24 mapped attractions and individual sightseeing links.

## Tech stack

Python, Streamlit, MySQL, TiDB Cloud, Folium, OpenStreetMap, Nominatim, OSRM and GitHub Actions.

## How it works

The app retrieves destinations and attractions from a relational database. A* search uses a minimum spanning tree heuristic to find a visit order. The planner compares routes based on cost and travel time, then checks if the itinerary fits the available days and budget.

The public app uses TiDB Cloud, a MySQL-compatible database. Catalogue queries are cached for 15 minutes to avoid repeatedly fetching the same data.

## Example trip

Dehradun → Mussoorie → Rishikesh

- Duration: 3 days
- Travelers: 2
- Budget: ₹15,000
- Interests: Nature and sightseeing

Turn on round-trip planning if you want to return to Dehradun.

## Run locally

Install [Python](https://www.python.org/) (3.12 recommended) and MySQL, then install the dependencies:

```bash
python -m pip install -r requirements.txt
```

Run the following SQL scripts in MySQL Workbench in order:

1. `setup_mysql.sql`
2. `update_catalogue.sql`
3. `enrich_coordinates.sql`

Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and enter your database credentials. Keep this file private.

```bash
python database.py
python -m streamlit run main.py
```

## Project structure

| File | Purpose |
| --- | --- |
| `main.py` | Streamlit interface |
| `planner.py` | Trip planning and constraints |
| `route_optimizer.py` | A* and uniform-cost search |
| `schedule.py` | Day-wise itinerary |
| `database.py` | MySQL connection and queries |
| `route_service.py`, `location_service.py` | Routing and location services |
| `map_view.py` | Interactive maps |

## Testing

The project has 65 passing automated tests. Route optimization was additionally checked using 1,200 seeded A*/UCS comparisons against exhaustive search.

```bash
python -m unittest discover -s tests -v
python -m examples.benchmark_routes
```

[GitHub Actions](https://github.com/ananyab05/Roam-India/actions) · [QA report](docs/QA_REPORT.md) · [Benchmark results](docs/BENCHMARK_RESULT.txt)

## Limitations

- Travel costs and durations are estimates, not live fares or schedules.
- Attraction data is curated, and some island and ferry routes are not supported.
- The app uses classical AI search to compare candidate routes. It does not train an ML model, guarantee a globally optimal itinerary, or make bookings.

## Data and credits

- Regions: [Election Commission of India](https://www.eci.gov.in/faq/1/6?hl=en-US) and [Ministry of Home Affairs](https://mha.gov.in/files/annual_reports_documents/AREnglish_24032026.pdf#page=80).
- City coordinates: [GeoNames](https://www.geonames.org/export/) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Source records are in the `data/` directory.
- Attraction references: [Uttarakhand Tourism](https://www.uttarakhandtourism.gov.in/destination/rishikesh), [Himachal Tourism](https://himachaltourism.gov.in/destination/manali/), [Darjeeling](https://www.incredibleindia.gov.in/en/west-bengal/darjeeling/10-unmissable-adventures-in-darjeeling), [Colva Beach](https://www.incredibleindia.gov.in/en/goa/goa/colva-beach), [Corbyn's Cove](https://www.incredibleindia.gov.in/en/andaman-and-nicobar-islands/sri-vijaya-puram/corbyns-cove), [Cellular Jail](https://www.incredibleindia.gov.in/en/andaman-and-nicobar-islands/sri-vijaya-puram/cellular-jail), [Brahma Sarovar](https://www.incredibleindia.gov.in/en/haryana/kurukshetra/brahma-sarovar), [Chitrakote Falls](https://www.incredibleindia.gov.in/en/chhattisgarh/jagdalpur/chitrakote-waterfalls).
- Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Photo and font credits: [assets/CREDITS.md](assets/CREDITS.md).

The deployed demo uses stored coordinates and estimated transport data. See the [deployment guide](docs/DEPLOYMENT.md) for hosting and API configuration, and follow the [Nominatim](https://operations.osmfoundation.org/policies/nominatim/), [OSRM](https://github.com/Project-OSRM/osrm-backend/wiki/Demo-server) and [OSM tile](https://operations.osmfoundation.org/policies/tiles/) usage policies.