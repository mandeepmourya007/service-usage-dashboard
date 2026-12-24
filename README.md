# Service Usage Dashboard

A small operations dashboard for scanning usage, error rate, and spend across services.

The page includes a dual-axis trend chart (daily request bars and error-rate line), a switchable service comparison (requests, weighted error rate, or spend), a plain-language latest-day summary, and a paginated daily service table. Table rows are explicitly described as one service on one day; missing p95 values are labeled unavailable.

## Run

From this directory, run:

```sh
python3 app.py
```

Then open <http://127.0.0.1:8000>. The app uses only the Python standard library. Set `USAGE_DATA_PATH` to point at a different JSON file when needed. The default source is the included `data/service-usage.json`.

## Deploy on Render

The root `render.yaml` defines a Python web service, runs a compile check during build, starts the app with Render's `PORT`, and checks `/healthz`. Connect the GitHub repository to Render and deploy the Blueprint. Auto deploy is enabled for pushes to the linked branch.

## API

`GET /api/usage` returns summary metrics, known services, daily service rows, and the worsening-service insight. Optional query parameters are `service`, `start`, `end`, and `search`. Search checks service and region names.

## Code layout

- `backend/data.py` implements the repository and source cleanup.
- `backend/metrics.py` contains the dashboard use case: filtering, aggregation, and trend detection.
- `backend/api.py` handles HTTP requests and serves the static UI.
- `static/` contains the page, styles, API client, filter controls, and rendering logic.
- `tests/test_data_handling.py` covers key source-data edge cases.

Run the tests from this directory with `python3 -m unittest discover -s tests`.

The repository pattern keeps file access replaceable without changing metrics logic. The service layer keeps aggregation out of HTTP and browser presentation code.

The backend reads the top-level JSON array in 64 KiB chunks into a temporary SQLite cache. It keeps only one JSON record at a time in parser memory, and exact duplicate fingerprints are indexed on disk. The first request scans the source; later filter requests read the cache instead of reparsing the large file. The cache is rebuilt when the source file's size or modification time changes and is removed when the server exits. A single exceptionally large JSON record still needs to fit in memory while it is decoded. Aggregations retain only service/day summaries in memory.

## Data handling

The included dataset is the supplied 30-day service usage file. Service names are lowercased, exact duplicate records are dropped, missing or invalid p95 values are represented as unavailable, and negative costs are excluded from totals. Request and error counts are retained. On this data the app merges the `Payments-API` capitalization variant into `payments-api`, removes one identical repeated row, excludes one negative cost, and handles two missing latency values.

## One improvement I would make next

I would add a small snapshot trend chart and compare latency percentiles using the original request-level distribution. The supplied file only has daily p95 values, so averaging them cannot produce a mathematically exact p95 for a larger date range.
