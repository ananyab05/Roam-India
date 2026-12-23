# Deployment checklist (not yet deployed)

The app is a Python Streamlit application and depends on a MySQL server. Local Workbench or MySQL on a laptop is **not reachable from a public host** by default.

1. Keep the app running and verify the manual QA checklist locally.
2. Create a GitHub repository containing these project files. Do not commit .streamlit/secrets.toml, local passwords, database connection dumps, TLS private keys or a populated local database.
3. Set up a remotely reachable managed MySQL database. Import setup_mysql.sql, update_catalogue.sql and enrich_coordinates.sql once. Create an app-specific low-privilege read-only account limited to the catalogue; do not deploy with root credentials. Follow the database provider's firewall and verified TLS instructions.
4. Choose deployment hosting. [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud) can deploy a GitHub repository with main.py as the entry point. Choose a tested Python version such as 3.12. See the [official deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy).
5. Configure protected [Streamlit secrets](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management). Example (replace locally with your real values; never paste credentials into GitHub or chat):

```toml
ROAM_OFFLINE_DEMO = "true"

[mysql]
host = "YOUR_MANAGED_MYSQL_HOST"
port = 3306
user = "YOUR_READ_ONLY_USER"
password = "YOUR_PRIVATE_PASSWORD"
database = "roam_india"
# ssl_ca = "path-to-provider-ca.pem"
```

The app also accepts MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE and MYSQL_SSL_CA environment variables. When MYSQL_SSL_CA is configured, it verifies the server certificate and identity.

6. **Map provider decision:** The existing Nominatim and OSRM public endpoints are for limited educational use, not an unrestricted public deployment. Read [Nominatim's policy](https://operations.osmfoundation.org/policies/nominatim/) (1 request/second maximum, no autocomplete, cache, attribution and developer responsibility), [OSRM demo restrictions](https://github.com/Project-OSRM/osrm-backend/wiki/Demo-server), and [OSM tile usage policy](https://operations.osmfoundation.org/policies/tiles/). For a public portfolio demonstration, set ROAM_OFFLINE_DEMO=true, or deliberately choose a provider whose terms cover your expected usage. The offline setting disables live geocoding and road API calls and uses known catalogue coordinates plus clearly labeled mainland road estimates. The interactive map still requests OpenStreetMap tiles, so verify tile terms or configure appropriate map tiles for higher traffic. For compatible providers you can set ROAM_GEOCODER_URL (Nominatim-compatible search endpoint), ROAM_ROUTER_URL (OSRM-compatible driving endpoint), and ROAM_USER_AGENT (identifying contact). If a provider requires additional authentication or different API formats, adapt the service client rather than inserting secrets into public links.
7. Launch the public demo and verify a normal trip, low-budget warning, a round trip, and an unavailable route. Ensure the photo attribution disclosure and map attribution are visible. Confirm no credential leakage and no crash when providers are down. Only then put the public link on the résumé.

Future edits can be pushed to the same GitHub repository; the hosted app can redeploy from the committed source. Database migrations are separate and should be checked before production updates.
