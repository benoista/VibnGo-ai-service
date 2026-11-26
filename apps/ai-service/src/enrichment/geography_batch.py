import argparse
import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import shapefile
from pyproj import CRS
from shapely import make_valid, union_all
from shapely.errors import GEOSException
from shapely.geometry import box, mapping, shape

from src.enrichment.geography_prototype import collect, digest, read_zones
from src.enrichment.import_destinations import DATA_FILE
from src.enrichment.osm_extract import radius_area

DEFAULT_MANIFEST = Path(__file__).with_name("geography_batch_config.json")
SCHEMA_VERSION = 1
METHOD_VERSION = "1.1"
LAND_SOURCE = "https://osmdata.openstreetmap.de/data/land-polygons.html"
ROLES = {"historique", "vie_locale", "anime", "nature"}

AUDIT_FLAGS = {
    **dict.fromkeys("dubai_ae punta_cana_do cancun_mx ho_chi_minh_city_vn vancouver_ca marne_la_vallee_fr honolulu_us denpasar_id phuket_th rhodes_gr pattaya_chonburi_th".split(), "scope_review"),
    **dict.fromkeys("zhuhai_cn riyadh_sa mecca_sa abu_dhabi_ae medina_sa edinburgh_gb new_york_city_us".split(), "osm_category_review"),
}
FIRST_PILOT = {"paris_fr", "barcelona_es", "lisbon_pt", "dubai_ae"}


def save_json(path, value):
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            json.dump(value, file, ensure_ascii=False, indent=2, allow_nan=False)
            file.write("\n")
            file.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def configured_zones(spec, boundary):
    if boundary is not None:
        zones = read_zones(boundary, spec)
    else:
        zones = {}
        for row in spec["zones"]:
            west, south, east, north = row["bounds"]
            if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
                raise ValueError(f"Emprise invalide pour {row['id']}")
            if row["id"] in zones:
                raise ValueError(f"Zone en double ({row['id']})")
            zones[row["id"]] = {
                "label": row["label"], "roles": row["roles"], "geometry": box(west, south, east, north),
            }
    if not zones or any(set(zone["roles"]) - ROLES for zone in zones.values()):
        raise ValueError("Zones absentes ou catégories invalides")
    return zones


def clipped_land(land_file, bounds):
    window = box(*bounds)
    with shapefile.Reader(str(land_file)) as reader:
        pieces = [
            make_valid(shape(item.__geo_interface__)).intersection(window)
            for item in reader.iterShapes(bbox=bounds)
        ]
    mask = union_all(pieces)
    if mask.is_empty or mask.area <= 0:
        raise ValueError("Aucune surface terrestre mesurable dans le masque")
    return mask


def run_city(destination_id, city, spec, pbf_dir, land_file, land_digest, output_dir):
    pbf = pbf_dir / spec["pbf"]
    boundary = pbf_dir / spec["boundary"] if spec.get("boundary") else None
    catalog_record = json.dumps(city, ensure_ascii=False, sort_keys=True)
    inputs = {
        "method_version": METHOD_VERSION,
        "pbf_sha256": digest(pbf),
        "land_sha256": land_digest,
        "boundary_sha256": digest(boundary) if boundary else None,
        "definition_sha256": hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest(),
        "catalog_record_sha256": hashlib.sha256(catalog_record.encode()).hexdigest(),
    }
    output = output_dir / f"{destination_id}.json"
    if output.is_file():
        try:
            prior = json.loads(output.read_text(encoding="utf-8"))
            if (isinstance(prior, dict) and prior.get("schema_version") == SCHEMA_VERSION and prior.get("inputs") == inputs
                and prior.get("destination_id") == destination_id and
                all(key in prior for key in ("historical_2km", "reference_recount_2km", "perimeter", "zones", "quality"))):
                return "cached", prior["quality"]
        except (ValueError, TypeError):
            pass

    zones = configured_zones(spec, boundary)
    envelope = union_all([zone["geometry"] for zone in zones.values()])
    reference = radius_area(city["latitude"], city["longitude"])
    mask = clipped_land(land_file, envelope.union(reference).bounds)
    measurements = collect(pbf, city, zones, land_mask=mask)
    historic = city["osm"]
    baseline = measurements["baseline"]
    baseline_matches = all(baseline["poi_counts"][key] == count for key, count in historic["counts"].items())
    quality = {
        "historical_counts_match": baseline_matches,
        "boundary_status": spec.get("boundary_status", "approximate_sample"),
        "osm_extent_check": "header_bbox_only",
        "osm_completeness": "not_validated",
        "land_mask_method": "coastline_mask_without_inland_water_correction",
        "review_required": True,
    }
    if not baseline_matches:
        quality["historical_counts_note"] = "Vérifier le millésime et les filtres du PBF"
    save_json(output, {
        "schema_version": SCHEMA_VERSION,
        "destination_id": destination_id,
        "inputs": inputs,
        "sources": {"osm_pbf": historic.get("source_url"), "land": LAND_SOURCE, "boundary": spec["source"]},
        "historical_2km": historic,
        "reference_recount_2km": baseline,
        "perimeter": {
            "version": spec["version"], "kind": spec["kind"], "scope": spec["scope"],
            "geometry": mapping(envelope), "indicators": measurements["envelope"],
        },
        "zones": {
            zone_id: {
                "label": zone["label"], "roles": zone["roles"], "geometry": mapping(zone["geometry"]),
                "indicators": {key: value for key, value in measurements["zones"][zone_id].items()
                               if key not in {"label", "roles"}},
            }
            for zone_id, zone in zones.items()
        },
        "quality": quality,
    })
    return "computed", quality


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--pbf-dir", type=Path, required=True)
    parser.add_argument("--land-shapefile", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--city", action="append")
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    catalog = {city["id"]: city for city in json.loads(DATA_FILE.read_text(encoding="utf-8"))}
    if manifest.keys() - catalog.keys() or set(args.city or []) - manifest.keys():
        parser.error("Identifiant de destination inconnu ou absent du manifeste")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    crs = CRS.from_wkt(args.land_shapefile.with_suffix(".prj").read_text(encoding="utf-8"))
    if not crs.equals(CRS.from_epsg(4326), ignore_axis_order=True):
        parser.error("Le masque terrestre doit utiliser WGS84")
    mask_hashes = {
        ext: digest(args.land_shapefile.with_suffix(ext)) for ext in (".shp", ".shx", ".dbf", ".prj")
    }
    land_digest = hashlib.sha256(json.dumps(mask_hashes, sort_keys=True).encode()).hexdigest()
    jobs = {}
    for city_id, spec in manifest.items():
        if args.city and city_id not in args.city:
            continue
        try:
            state, quality = run_city(
                city_id, catalog[city_id], spec, args.pbf_dir, args.land_shapefile,
                land_digest, args.output_dir,
            )
            jobs[city_id] = {"state": state, "quality": quality}
        except (OSError, RuntimeError, TypeError, ValueError, KeyError, GEOSException) as exc:
            jobs[city_id] = {"state": "failed", "reason": str(exc)}
        print(f"{city_id} {jobs[city_id]['state']}", flush=True)

    inventory = {
        city_id: {
            "geography": (
                "configured" if city_id in manifest else "previous_prototype"
                if city_id in FIRST_PILOT else "unconfigured"
            ),
            "historical_osm": "present" if (city.get("osm") or {}).get("counts") else "missing",
            "audit_flag": AUDIT_FLAGS.get(city_id),
        }
        for city_id, city in catalog.items()
    }
    save_json(args.output_dir / "run-report.json", {
        "schema_version": SCHEMA_VERSION, "land_file_sha256": mask_hashes,
        "jobs": jobs, "inventory": inventory,
    })
    return any(job["state"] == "failed" for job in jobs.values())


if __name__ == "__main__":
    raise SystemExit(main())
