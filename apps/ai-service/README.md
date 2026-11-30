# AI Service

FastAPI service that exposes a chat endpoint backed by [Ollama](https://ollama.com).

## Requirements

- Python 3.11+
- [Ollama](https://ollama.com) (running natively for dev, or containerized for prod)
- Docker & Docker Compose (optional, for containerized runs)

## Setup

1. Copy the environment file and adjust as needed:

   ```bash
   cp .env.example .env
   ```

2. Install dependencies — **only needed if you run the service locally without Docker**. When running via `docker compose`, the `Dockerfile` installs them at build time, so this step can be skipped:

   ```bash
   pip install -r requirements.txt
   ```

## Environment variables

| Variable       | Description                                                                 |
| -------------- | ---------------------------------------------------------------------------- |
| `OLLAMA_HOST`  | URL of the Ollama server (e.g. `http://host.docker.internal:11434` in dev). |
| `OLLAMA_MODEL` | Model name to use for generation (e.g. `mistral`).                          |
| `OLLAMA_TIMEOUT` | Optional. Seconds to wait for Ollama (default `60`).                       |

## Running

### Locally

```bash
uvicorn main:app --reload
```

### With Docker Compose

Dev (Ollama running natively on the host):

```bash
docker compose up
```

Prod (Ollama containerized alongside the service):

```bash
docker compose --profile prod up
```

The service is available at `http://localhost:8000`.

## API

### `GET /health`

Health check.

```json
{ "status": "ok" }
```

### `POST /chat`

Forwards a prompt to Ollama and returns its response.

Request body:

```json
{ "prompt": "Hello, how are you?" }
```

## Import the destination catalog

`src/data/destinations_reference.json` defines the 100 stable IDs, countries, rank provenance and verified GeoNames IDs. The catalog uses the **2024** Euromonitor attractiveness index, whose full ranking was reproduced by Forbes in February 2025. Euromonitor's public materials for the 2025 edition do not provide the full ranked table. GeoNames country and territory codes identify the matched place records. The population field uses each record's reported population, which can represent different geographic extents across destinations.

From `apps/ai-service`, import missing GeoNames data from the official [cities500.zip export](https://download.geonames.org/export/dump/cities500.zip):

```bash
python -m src.enrichment.import_destinations --geonames-export /path/to/cities500.zip
```

Omit `--geonames-export` to use the GeoNames service with `GEONAMES_USERNAME` from the environment. Each successful destination is merged into the catalog and saved atomically. Rerun the same command to retry incomplete records. The command reports unresolved IDs and exits with a nonzero status if any remain. GeoNames imports preserve existing OpenStreetMap data.

Location data © [GeoNames](https://www.geonames.org/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Enrich destinations from local OpenStreetMap extracts

Install the optional PBF readers in your project environment:

```bash
uv pip install osmium shapely
```

From `apps/ai-service`, run the import with a directory containing PBF extracts named after the destination IDs. For the pilot, use `paris_fr.osm.pbf`, `barcelona_es.osm.pbf` and `lisbon_pt.osm.pbf`. Each extract must cover the full 2 km radius around its destination center.

```bash
python -m src.enrichment.import_destinations --osm-extract-dir /path/to/extracts
```

Use `--osm-limit 3` to process a small batch and `--osm-status` to audit the full catalog. Successful destinations are saved after each calculation. A rerun skips any destination with existing counts and retries incomplete destinations for which a PBF is present. A partial batch prints a status report and exits with a nonzero status while destinations remain incomplete.

The import counts tagged nodes, ways and assembled multipolygon relations intersecting the 2 km search area. Use the destination's GeoNames point as the center. The status report identifies destinations whose geographic extent merits review. The collection uses city extracts from [BBBike](https://download.bbbike.org/osm/bbbike/) and regional extracts from [Geofabrik](https://download.geofabrik.de/). © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).

## Contributing

1. Create a branch from `main` for your change.
2. Keep changes scoped to the AI service (`apps/ai-service`).
3. Make sure the service starts and `/health` and `/chat` work locally before opening a PR:

   ```bash
   uvicorn main:app --reload
   curl http://localhost:8000/health
   ```

4. Update `.env.example` and this README if you add or change environment variables or endpoints.
5. Open a pull request with a clear description of the change and how it was tested.
