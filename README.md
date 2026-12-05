# HeatGuard — nearby heat-safety search

HeatGuard searches OpenStreetMap for potential nearby water, rest, and health-support places, with suggestions tailored to gig workers, traffic police, and construction workers.

## Requirements

- Python 3.10 or newer
- A Groq API key
- Internet access to the public OpenStreetMap Nominatim and Overpass services

The backend uses FastAPI, Uvicorn, Pydantic Settings, and LangChain's Groq integration. No Node.js, Google Maps API key, or Google Cloud billing account is needed.

## Run locally on Windows

From the `Map` folder:

1. Copy the environment template and add your Groq key:

   ```powershell
   Copy-Item .env.example .env
   ```

   Edit `.env` and replace `your_groq_api_key` with your own key. Do not commit `.env`.

2. Install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

3. Start the app:

   ```powershell
   python -m app.main
   ```

4. Open `http://localhost:3000`. Interactive API documentation is available at `http://localhost:3000/docs`.

Press **Ctrl+C** in the terminal to stop the server. The Groq key remains server-side and is never returned to the browser.

## Project layout

```text
app/
  api/routes/       FastAPI endpoints and request handling
  core/             Settings, errors, and worker profiles
  llm/              Groq model, prompts, and structured search planning
  schemas/          Pydantic tool-output schemas and validation
  services/         Search orchestration, Overpass, Nominatim, and HTTP
  utils/            Coordinate and distance helpers
public/             Browser frontend (HTML, CSS, JavaScript)
tests/              Unit and API tests
```

## Configuration

All deployment-specific settings are read centrally through Pydantic Settings from environment variables or the `Map/.env` file. See [.env.example](./.env.example) for the complete list, including application host/port, Groq model and retry/timeout options, request/query limits, OSM service URLs, OpenFreeMap style URL, user agents, cache size, and Nominatim rate limit. Defaults preserve the current local behavior.

## How it works

1. The frontend submits the user's query, worker profile, and coordinates to `POST /api/search`.
2. LangChain `ChatGroq.with_structured_output(SearchPlan, method="function_calling")` uses a Pydantic schema to produce categories, radius, and result count. The backend validates these values before making any OSM request. The LLM only plans the search; it does not fetch places.
3. The Overpass service searches OSM, validates returned coordinates, calculates distances, and returns the existing JSON response shape sorted by distance.
4. `POST /api/place-coordinates` resolves an OSM feature through Nominatim. Results are cached, and uncached requests are rate-limited. The frontend uses the returned coordinates to open Google Maps directions; no Google Directions API is used.
5. The results view uses MapLibre GL JS with the OpenFreeMap Liberty style to show the entered location and every recommended place. `GET /api/config` only returns the public, keyless map style URL. OpenStreetMap remains the place-search and place-details data source.

OpenStreetMap coverage and details vary. Results cannot confirm shade, indoor cooling, water quality, availability, opening hours, safety, eligibility, or access. This search does not assess heat risk or diagnose illness. Public Nominatim and Overpass services are rate-limited and are not intended for high-volume production traffic. OpenStreetMap attribution is shown in the app.

## Tests

Run the Python tests from the `Map` folder:

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```
