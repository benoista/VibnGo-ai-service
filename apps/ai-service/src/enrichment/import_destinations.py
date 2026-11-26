import argparse
import asyncio
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

import httpx

from src.enrichment.geonames import get_city, read_city_export
from src.enrichment.osm import DESTINATION_RADIUS_METERS, POI_FILTERS, count_destination_pois
from src.enrichment.osm_extract import count_extract_pois

DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "destinations.json"
REFERENCE_FILE = DATA_FILE.with_name("destinations_reference.json")
OSM_PERIMETER_NOTES = {
    "pattaya_chonburi_th": "Le centre de Pattaya représente la destination composite.",
    "phuket_th": "Le centre de Phuket représente la ville.",
    "rhodes_gr": "Le centre de Rhodes représente la ville.",
    "marne_la_vallee_fr": "Le point GeoNames représente une destination qui s’étend sur plusieurs communes.",
    "punta_cana_do": "Le point GeoNames représente une partie de la zone touristique littorale.",
    "delhi_in": "Le point GeoNames correspond à Delhi. La région métropolitaine est plus vaste.",
    "jerusalem_il": "Le cercle est centré sur le point GeoNames et peut traverser des limites administratives.",
}


def _index_cities(cities):
    indexed = {}
    geonames_ids = set()
    for city in cities:
        city_id = city["id"]
        code = city["country_code"]
        if (
            not re.fullmatch(r"[A-Z]{2}", code)
            or not re.fullmatch(r"[a-z0-9]+(?:_[a-z0-9]+)*", city_id)
            or not city_id.endswith(f"_{code.lower()}")
        ):
            raise ValueError(f"Identifiant ou code pays invalide ({city_id}, {code})")
        geonames_id = city["geonames_id"]
        if type(geonames_id) is not int or geonames_id <= 0:
            raise ValueError(f"Identifiant GeoNames invalide pour {city_id}")
        if city_id in indexed or geonames_id in geonames_ids:
            raise ValueError(f"Destination en double ({city_id}, GeoNames {geonames_id})")
        indexed[city_id] = city
        geonames_ids.add(geonames_id)
    return indexed


def _has_valid_geonames(city):
    latitude = city.get("latitude")
    longitude = city.get("longitude")
    population = city.get("population")
    return (
        type(latitude) in (float, int) and -90 <= latitude <= 90
        and type(longitude) in (float, int) and -180 <= longitude <= 180
        and type(population) is int and population >= 0
    )


def _save_cities(cities):
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=DATA_FILE.parent, delete=False
    ) as stream:
        temporary = Path(stream.name)
        try:
            json.dump(list(cities.values()), stream, indent=2, ensure_ascii=False)
            stream.write("\n")
            stream.close()
            temporary.replace(DATA_FILE)
        finally:
            temporary.unlink(missing_ok=True)


async def _enrich_osm(city, extract_dir, refresh):
    extract = extract_dir / f"{city['id']}.osm.pbf" if extract_dir else None
    if extract is not None and not extract.is_file():
        return
    source = "pbf" if extract is not None else "overpass"
    osm = city.get("osm") or {}
    if (
        not refresh and osm.get("source") == source
        and osm.get("radius_m") == DESTINATION_RADIUS_METERS
        and osm.get("counts", {}).keys() == POI_FILTERS.keys()
    ):
        return
    print(f"Collecte OpenStreetMap pour {city['name']}...", flush=True)
    try:
        if extract is not None:
            counts = count_extract_pois(extract, city["latitude"], city["longitude"])
        else:
            counts = await count_destination_pois(city["latitude"], city["longitude"])
    except (RuntimeError, OSError, httpx.HTTPError) as exc:
        print(f"Collecte OSM indisponible pour {city['id']} ({exc})", flush=True)
        return
    city["osm"] = {
        "radius_m": DESTINATION_RADIUS_METERS,
        "source": source,
        "collected_at": datetime.now(UTC).isoformat(),
        "counts": counts,
    }


def osm_complete(city):
    osm = city.get("osm") or {}
    counts = osm.get("counts")
    return (
        osm.get("radius_m") == DESTINATION_RADIUS_METERS
        and isinstance(counts, dict)
        and counts.keys() == POI_FILTERS.keys()
        and all(type(value) is int and value >= 0 for value in counts.values())
    )


def osm_status(cities, failures=None):
    failures = failures or {}
    return {
        "total": len(cities),
        "complete": sum(osm_complete(city) for city in cities.values()),
        "missing": {
            city_id: failures.get(
                city_id,
                "comptage existant à contrôler manuellement"
                if (city.get("osm") or {}).get("counts") is not None
                else "en attente d’un extrait PBF",
            )
            for city_id, city in cities.items() if not osm_complete(city)
        },
        "perimeter_notes": {
            city_id: note for city_id, note in OSM_PERIMETER_NOTES.items()
            if city_id in cities
        },
    }


def enrich_osm_extracts(extract_dir: Path, limit: int | None = None):
    cities = _index_cities(json.loads(DATA_FILE.read_text(encoding="utf-8")))
    failures = {}
    attempted = 0
    for city_id, city in cities.items():
        if city.get("osm") and city["osm"].get("counts") is not None:
            continue
        path = extract_dir / f"{city_id}.osm.pbf"
        if not path.is_file():
            continue
        if limit is not None and attempted >= limit:
            break
        attempted += 1
        print(f"Collecte OpenStreetMap pour {city_id}...", flush=True)
        try:
            counts = count_extract_pois(path, city["latitude"], city["longitude"])
        except (RuntimeError, OSError, ValueError) as exc:
            failures[city_id] = str(exc)
            continue
        city["osm"] = {
            **(city.get("osm") or {}),
            "radius_m": DESTINATION_RADIUS_METERS,
            "source": "pbf",
            "collected_at": datetime.now(UTC).isoformat(),
            "counts": counts,
        }
        if city_id in OSM_PERIMETER_NOTES:
            city["osm"]["perimeter_note"] = OSM_PERIMETER_NOTES[city_id]
        _save_cities(cities)
    return osm_status(cities, failures)


async def import_destinations(
    refresh_osm: bool = False,
    osm_extract_dir: Path | None = None,
    geonames_export: Path | None = None,
) -> list[str]:
    reference = json.loads(REFERENCE_FILE.read_text(encoding="utf-8"))
    roster = _index_cities(reference["destinations"])
    if len(roster) != 100 or {city["euromonitor_rank"] for city in roster.values()} != set(range(1, 101)):
        raise ValueError("Le référentiel doit contenir les 100 rangs du classement")
    existing = json.loads(DATA_FILE.read_text(encoding="utf-8")) if DATA_FILE.exists() else []
    cities = _index_cities(existing)
    for city_id, row in roster.items():
        if city_id in cities and cities[city_id]["geonames_id"] != row["geonames_id"]:
            raise ValueError(f"Identifiant GeoNames divergent pour {city_id}")
    # Detect an existing record for the same GeoNames entry under another stable ID.
    _index_cities({**roster, **cities}.values())

    missing_ids = {
        row["geonames_id"] for city_id, row in roster.items()
        if not _has_valid_geonames(cities.get(city_id, {}))
    }
    export = (
        read_city_export(geonames_export, missing_ids)
        if geonames_export is not None and missing_ids else {}
    )
    failures = {}
    async with httpx.AsyncClient(timeout=20.0) as client:
        for city_id, row in roster.items():
            previous = cities.get(city_id, {})
            city = dict(previous)
            if row.get("geonames_note"):
                city["geonames_note"] = row["geonames_note"]
            city.update({key: row[key] for key in ("id", "name", "country", "country_code")})
            city.update(euromonitor_year=reference["edition"], euromonitor_rank=row["euromonitor_rank"])
            geonames_id = row["geonames_id"]
            if geonames_id in missing_ids:
                try:
                    place = (
                        export.get(geonames_id) if geonames_export is not None
                        else await get_city(client, geonames_id)
                    )
                    if place is None:
                        raise ValueError("entrée introuvable dans l’extrait GeoNames")
                    if (
                        place["geonames_id"] != geonames_id
                        or place["country_code"] != row["country_code"]
                        or not _has_valid_geonames(place)
                    ):
                        raise ValueError("identifiant, pays ou données GeoNames incohérents")
                except httpx.HTTPStatusError as exc:
                    failures[city_id] = f"HTTP {exc.response.status_code}"
                    continue
                except (httpx.RequestError, KeyError, TypeError, ValueError) as exc:
                    failures[city_id] = str(exc) if isinstance(exc, ValueError) else type(exc).__name__
                    continue
                city.update(place)

            if osm_extract_dir is not None or refresh_osm:
                await _enrich_osm(city, osm_extract_dir, refresh_osm)

            if city != previous:
                cities[city_id] = city
                _save_cities(cities)

    for city_id, reason in failures.items():
        print(f"GeoNames indisponible pour {city_id} ({reason})")
    print(f"{len(roster) - len(failures)}/{len(roster)} destinations du référentiel enrichies")
    return list(failures)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Importer les destinations VibnGo")
    parser.add_argument("--geonames-export", type=Path, help="Archive officielle GeoNames cities500.zip")
    parser.add_argument("--refresh-osm", action="store_true", help="Actualiser les comptages OpenStreetMap")
    parser.add_argument("--osm-extract-dir", type=Path, help="Dossier des extraits <id>.osm.pbf")
    parser.add_argument("--osm-limit", type=int, help="Nombre maximal d’extraits à traiter durant cette exécution")
    parser.add_argument("--osm-status", action="store_true", help="Auditer les comptages OSM sans les modifier")
    args = parser.parse_args()
    if args.osm_status:
        cities = _index_cities(json.loads(DATA_FILE.read_text(encoding="utf-8")))
        print(json.dumps(osm_status(cities), ensure_ascii=False, indent=2))
        raise SystemExit(0)
    osm_only = args.osm_extract_dir is not None and not args.refresh_osm and args.geonames_export is None
    if args.osm_limit is not None and (args.osm_limit < 1 or not osm_only):
        parser.error("--osm-limit exige un entier positif et une collecte locale OSM seule")
    if osm_only:
        if not args.osm_extract_dir.is_dir():
            parser.error("Le dossier d’extraits PBF est introuvable")
        status = enrich_osm_extracts(args.osm_extract_dir, limit=args.osm_limit)
        print(json.dumps(status, ensure_ascii=False, indent=2))
        raise SystemExit(bool(status["missing"]))
    failures = asyncio.run(import_destinations(args.refresh_osm, args.osm_extract_dir, args.geonames_export))
    raise SystemExit(bool(failures))
