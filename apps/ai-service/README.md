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

Travel assistant backed by Ollama (`/api/chat`). The service is stateless: the caller keeps the conversation history and sends it with each message. An English system prompt is added and tells the model to reply in `language`, and at most the last 10 exchanges (20 messages) of `history` are sent to the model. Without RAG, the assistant does not state prices, schedules, weather or events.

Request body:

```json
{
  "message": "Je cherche une ville calme",
  "history": [
    { "role": "user", "content": "Je pars de Lyon pour un week-end." },
    { "role": "assistant", "content": "Plutôt mer, montagne ou ville ?" }
  ],
  "summary": null,
  "traveler_profile_code": "voyageur_zen",
  "language": "fr"
}
```

| Field                   | Rules                                                                                              |
| ----------------------- | -------------------------------------------------------------------------------------------------- |
| `message`               | Required, not blank, at most 2000 characters.                                                      |
| `history`               | Optional, at most 100 messages. `role` is `user` or `assistant`; `content` is not blank, at most 4000 characters. |
| `summary`               | Optional, at most 4000 characters. The `summary` returned by the previous call, added to the system prompt. |
| `traveler_profile_code` | Optional. A code from `GET /profiles`; unknown codes are rejected (422). Its description is added to the system prompt. |
| `language`              | Optional, `fr` or `en` (case-insensitive). Defaults to `fr` when missing, `null` or empty.         |

Response:

```json
{
  "reply": "…",
  "intent": "recommendation",
  "summary": null,
  "summarized_messages": 0,
  "extracted_preferences": ["préfère les villes calmes"]
}
```

`intent` is the category of `message`: `recommendation`, `practical_question`, `feedback` or `off_topic`. It is `null` when the classification fails; the reply is still returned. For `off_topic`, the assistant politely brings the conversation back to travel.

Session summary: when `history` has more than 10 exchanges (20 messages), the oldest messages are summarized with the previous `summary` by the model, and only the last 5 exchanges (10 messages) are sent with the new summary. Summarizing down to 5 exchanges rather than 10 means one extra model call every 5 exchanges instead of one per turn.

- `summary` is the summary to send back on the next call. When nothing was summarized, it is the request's `summary`, unchanged.
- `summarized_messages` is the number of messages, at the start of `history`, now covered by `summary`. The caller removes them from its history, then appends the new exchange.
- If the summary fails (error, timeout or empty answer), the reply is still returned with only the last 10 exchanges, `summary` unchanged and `summarized_messages` set to `0`. The summary is retried on the next call.
- At most the 40 most recent messages to summarize are sent to the model; older ones are dropped.
- The summary is written as three lines of notes (`Wishes`, `Suggestions`, `Open questions`) in `language`, and takes about 3 s with `mistral` 7B on Apple Silicon. **Limit:** when summaries are chained, the model keeps the user's wishes but sometimes drops a previously rejected destination.

```python
history = history[response["summarized_messages"]:] + [
    {"role": "user", "content": message},
    {"role": "assistant", "content": response["reply"]},
]
summary = response["summary"]
```

If the reply reaches the generation limit (`num_predict`, 512 tokens), it is cut after its last complete sentence instead of in the middle of a word.

`extracted_preferences` is the memory of the trip being planned: the wishes and constraints that `message` states explicitly for this trip, written in `language` (for example `"part avec sa femme"`, `"cherche un weekend en amoureux"`, `"part en septembre"`, `"ne veut pas prendre l'avion"`), or `[]` when there are none, which is the most common case. Only `message` is read, with the previous assistant reply for context, so each wish is returned once, on the turn it is stated: the caller stores and merges them for this trip only. There is no memory across trips yet. Extraction runs alongside the intent classification.

- Each wish is labeled by the model with a category (occasion, period, duration, companions, setting, climate, activities, pace, accommodation, transport, budget) or `personal`. Only trip categories are returned: diet, health, religion, departure city, contact details and other personal data are dropped. The model labels this data more reliably than it leaves it out.
- An item containing a masking token is dropped, never unmasked. At most 5 wishes of 200 characters each are returned.
- If the extraction fails, the reply is still returned with `extracted_preferences: []`.
- **Limit:** a 7B model. On 19 test messages (`mistral`, Apple Silicon), no personal data was returned, in about 0.3 to 2 s, but some phrasing is clumsy and a reaction such as "too far" can come back as a wish.

Errors:

| Status | Cause                                                           |
| ------ | --------------------------------------------------------------- |
| 422    | Invalid request body.                                           |
| 502    | Ollama returned an error (for example, missing model) or an invalid response. |
| 503    | Ollama is unreachable.                                          |
| 504    | Ollama did not respond within `OLLAMA_TIMEOUT` seconds.         |

Privacy:

- The traveler profile is sent to the model as its description only, so that the model does not repeat the profile name to the user. The questionnaire vector is never sent.
- E-mail addresses and phone numbers in `message`, `history` and `summary` are replaced with UUID tokens (for example `[email:…]`) before the model call. Tokens are restored in `reply` and `summary`, so the caller gets the original values back. The summary prompt also tells the model to leave out names, contact details and sensitive personal information.
- Logs contain metadata only: status, duration, intent, number of summarized messages and error type. Message contents, summaries and preferences are never logged.
- **Limit:** detection is rule-based. Names and other personal data written in free text (for example "je m'appelle Jean Dupont") are not detected and reach the model.

## Tests

Tests mock Ollama and do not need it to run:

```bash
pip install -r requirements-dev.txt
pytest
```

## Chat from the terminal

With the service running, talk to the assistant like a user. The script keeps the history and summary like the back, and shows the intent, response time and extracted preferences of each reply:

```bash
python -m evals.chat --language fr --profile voyageur_zen
```

Type `/reset` to start a new conversation and `/quit` to exit. Use `--url` if the service is not on `http://localhost:8000`.

### Debug mode

To see what is sent to the model, start the service with `CHAT_DEBUG=true`, then run the chat with `--debug`:

```bash
CHAT_DEBUG=true uvicorn main:app --reload
python -m evals.chat --debug
```

With Docker, set `CHAT_DEBUG=true` in `.env`, recreate the container so that it reads `.env` again, then run the chat inside it:

```bash
docker compose up -d --force-recreate ai-service
docker compose exec ai-service python -m evals.chat --debug
```

Each turn then shows every model call (summary, intent, preferences, reply) with its duration, whether it stopped at `num_predict`, options, messages as sent (e-mails and phone numbers masked) and raw output. Fixed prompts are shown by name, such as `<SYSTEM_PROMPT>`; add `--full-prompts` to print them in full. In debug mode, `/chat` responses, including errors, carry a `debug` field with these calls.

**Never enable `CHAT_DEBUG` in production:** responses then contain the whole conversation as sent to the model. The service logs a warning at startup when it is enabled. Logs still contain metadata only.

## Evaluate intent classification

`evals/intent_cases.json` lists messages with their expected intent. With Ollama running, measure the success rate and latency of the classification on the real model:

```bash
python -m evals.evaluate_intents --runs 2
```

Last results (`mistral` 7B, Apple Silicon, 2 runs of 44 cases): 98% success (recommendation 20/20, practical_question 22/22, feedback 24/26, off_topic 20/20), median latency 0.47 s, p95 0.59 s.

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
