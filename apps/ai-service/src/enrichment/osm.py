import httpx

OVERPASS_URL = "https://overpass.private.coffee/api/interpreter"
OVERPASS_FALLBACK_URL = "https://overpass-api.de/api/interpreter"
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
DESTINATION_RADIUS_METERS = 2_000
POI_FILTERS = {
    "restaurants": ("amenity", ("restaurant",)),
    "bars_et_sorties": ("amenity", ("bar", "pub", "nightclub")),
    "musees": ("tourism", ("museum",)),
    "monuments": ("historic", ("monument", "memorial")),
    "attractions": ("tourism", ("attraction",)),
    "parcs_et_jardins": ("leisure", ("park", "garden", "nature_reserve")),
    "hebergements": ("tourism", ("hotel", "hostel", "guest_house", "apartment", "motel")),
    "lieux_culturels": ("amenity", ("arts_centre", "theatre", "library")),
}

async def _query_counts(query: str, expected: int) -> list[int]:
    async with httpx.AsyncClient(
        timeout=httpx.Timeout(30.0, connect=5.0),
        headers={
            "User-Agent": "VibnGo-StudentProject/0.1 (OpenStreetMap data research)"
        }
    ) as client:
        failures = []
        for url in (OVERPASS_URL, OVERPASS_FALLBACK_URL):
            try:
                response = await client.post(url, data={"data": query})
                response.raise_for_status()
            except httpx.TransportError as exc:
                failures.append(f"{url} ({type(exc).__name__})")
                continue
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code not in RETRYABLE_STATUS_CODES:
                    raise
                failures.append(f"{url} (HTTP {exc.response.status_code})")
                continue

            try:
                data = response.json()
                elements = data["elements"]
                if data.get("remark") or len(elements) != expected:
                    raise ValueError("comptage incomplet")
                if any(element["type"] != "count" for element in elements):
                    raise ValueError("type de résultat inattendu")
                return [int(element["tags"]["total"]) for element in elements]
            except (ValueError, KeyError, TypeError) as exc:
                failures.append(f"{url} (réponse de comptage invalide : {exc})")

    raise RuntimeError("Comptage Overpass indisponible. " + " ; ".join(failures))


async def count_restaurants(latitude: float, longitude: float) -> int:
    query = (
        "[out:json][timeout:25];"
        f'nwr["amenity"="restaurant"](around:500,{latitude},{longitude});'
        "out count;"
    )
    return (await _query_counts(query, expected=1))[0]

async def count_destination_pois(latitude: float, longitude: float) -> dict[str, int]:
    around = f"(around:{DESTINATION_RADIUS_METERS},{latitude},{longitude})"
    query = "[out:json][timeout:25];\n" + "\n".join(
        f'nwr["{key}"~"^({"|".join(values)})$"]{around}; out count;'
        for key, values in POI_FILTERS.values()
    )
    counts = await _query_counts(query, expected=len(POI_FILTERS))
    return dict(zip(POI_FILTERS, counts, strict=True))
