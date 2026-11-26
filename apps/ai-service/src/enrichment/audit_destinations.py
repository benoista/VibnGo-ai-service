import argparse
import hashlib
import json
import math
import re
from collections import Counter
from datetime import datetime
from pathlib import Path
from statistics import quantiles
from urllib.parse import urlsplit

from src.enrichment.geonames import read_city_export
from src.enrichment.import_destinations import DATA_FILE, REFERENCE_FILE
from src.enrichment.osm import DESTINATION_RADIUS_METERS, POI_FILTERS
from src.enrichment.osm_extract import count_extract_pois_many

EXPECTED_COUNT = 100
REFERENCE_FIELDS = ("name", "country", "country_code", "geonames_id", "euromonitor_rank")

PBF_SCENARIOS = {
    "gcc-states-latest.osm.pbf": {
        "dubai_ae": {"Downtown Dubai": (25.1972, 55.2744), "Dubai Marina": (25.0771, 55.139)},
    },
    "haiti-and-domrep-latest.osm.pbf": {
        "punta_cana_do": {"Bávaro": (18.683, -68.407), "Cap Cana": (18.493, -68.404)},
    },
    "mexico-latest.osm.pbf": {"cancun_mx": {"Punta Cancún": (21.131, -86.749)}},
    "Saigon.osm.pbf": {"ho_chi_minh_city_vn": {"Bến Thành": (10.7725, 106.6980)}},
    "thailand-latest.osm.pbf": {
        "phuket_th": {"Patong": (7.896, 98.297)},
        "pattaya_chonburi_th": {"Jomtien": (12.886, 100.875)},
    },
    "greece-latest.osm.pbf": {"rhodes_gr": {"Lindos": (36.092, 28.088)}},
    "hawaii-latest.osm.pbf": {"honolulu_us": {"Waikīkī": (21.278, -157.828)}},
    "Vancouver.osm.pbf": {"vancouver_ca": {"Downtown – Waterfront": (49.2857, -123.1114)}},
    "ile-de-france-latest.osm.pbf": {"marne_la_vallee_fr": {"Chessy": (48.8708, 2.7811)}},
    "nusa-tenggara-latest.osm.pbf": {"denpasar_id": {"Sanur": (-8.6927, 115.2627)}},
}


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Clé JSON en double : {key}")
        result[key] = value
    return result


def valid_coordinate(value, limit):
    return type(value) in (float, int) and -limit <= value <= limit


def distribution(values):
    ordered = sorted(values)
    q1, median, q3 = quantiles(ordered, n=4, method="inclusive")
    log_q1, _, log_q3 = quantiles([math.log1p(n) for n in ordered], n=4, method="inclusive")
    log_iqr = log_q3 - log_q1
    raw_iqr = q3 - q1
    return {
        "n": len(ordered), "min": ordered[0], "q1": q1, "median": median,
        "q3": q3, "max": ordered[-1], "zeros": ordered.count(0),
        "log_tukey_bounds_as_counts": [
            math.expm1(log_q1 - 1.5 * log_iqr), math.expm1(log_q3 + 1.5 * log_iqr)
        ],
        "raw_tukey_bounds": [q1 - 1.5 * raw_iqr, q3 + 1.5 * raw_iqr],
    }


def audit(cities, reference, geonames=None):
    issues = []
    duplicate_checks = {
        key: Counter(city.get(key) for city in cities)
        for key in ("id", "geonames_id", "euromonitor_rank")
    }
    for key, frequencies in duplicate_checks.items():
        for value, frequency in frequencies.items():
            if frequency > 1:
                issues.append(f"{key} en double : {value} ({frequency})")

    expected = {city["id"]: city for city in reference["destinations"]}
    if len(cities) != EXPECTED_COUNT:
        issues.append(f"Nombre de destinations : {len(cities)} au lieu de {EXPECTED_COUNT}")
    if (
        len(reference["destinations"]) != EXPECTED_COUNT
        or len(expected) != EXPECTED_COUNT
        or {city["euromonitor_rank"] for city in expected.values()} != set(range(1, EXPECTED_COUNT + 1))
    ):
        issues.append("Référentiel : identifiants ou rangs incomplets")
    if set(expected) != duplicate_checks["id"].keys():
        issues.append("Les identifiants diffèrent de ceux du référentiel")

    coordinates = Counter()
    values = {category: [] for category in POI_FILTERS}
    zero_clusters = {}
    missing_provenance = []
    providers = Counter()
    for city in cities:
        city_id = city.get("id")
        reference_row = expected.get(city_id, {})
        for field in REFERENCE_FIELDS:
            if not city.get(field) or city.get(field) != reference_row.get(field):
                issues.append(f"{city_id}: {field} absent ou différent du référentiel")
        if city.get("euromonitor_year") != reference["edition"]:
            issues.append(f"{city_id}: année du classement incohérente")
        code = city.get("country_code")
        if not (
            isinstance(code, str) and re.fullmatch(r"[A-Z]{2}", code)
            and isinstance(city_id, str)
            and re.fullmatch(r"[a-z0-9]+(?:_[a-z0-9]+)*", city_id)
            and city_id.endswith(f"_{code.lower()}")
        ):
            issues.append(f"{city_id}: format d’identifiant ou de code pays invalide")

        latitude, longitude = city.get("latitude"), city.get("longitude")
        if valid_coordinate(latitude, 90) and valid_coordinate(longitude, 180):
            coordinates[(latitude, longitude)] += 1
        else:
            issues.append(f"{city_id}: coordonnées absentes ou hors limites")
        population = city.get("population")
        if type(population) is not int or population <= 0:
            issues.append(f"{city_id}: population absente ou non positive")
        if geonames is not None:
            original = geonames.get(city.get("geonames_id"), {})
            to_compare = ("geonames_id", "country_code", "latitude", "longitude", "population")
            if not original or any(city.get(key) != original.get(key) for key in to_compare):
                issues.append(f"{city_id}: divergence avec l’archive GeoNames")

        osm = city.get("osm")
        if not isinstance(osm, dict):
            issues.append(f"{city_id}: bloc OSM manquant ou invalide")
            continue
        if osm.get("radius_m") != DESTINATION_RADIUS_METERS:
            issues.append(f"{city_id}: rayon OSM invalide")
        if osm.get("source") != "pbf":
            issues.append(f"{city_id}: source OSM différente de pbf")
        try:
            timestamp = datetime.fromisoformat(osm["collected_at"])
            if timestamp.utcoffset() is None:
                raise ValueError("fuseau manquant")
        except (KeyError, TypeError, ValueError):
            issues.append(f"{city_id}: date de collecte absente ou invalide")
        source_url = osm.get("source_url")
        if not source_url:
            missing_provenance.append(city_id)
        else:
            try:
                source = urlsplit(source_url)
                if source.scheme != "https" or not source.hostname:
                    raise ValueError("URL PBF invalide")
                providers[source.hostname] += 1
            except (AttributeError, TypeError, ValueError):
                issues.append(f"{city_id}: URL de provenance PBF invalide")
        counts = osm.get("counts")
        if not isinstance(counts, dict) or counts.keys() != POI_FILTERS.keys():
            issues.append(f"{city_id}: catégories OSM absentes ou inattendues")
        if not isinstance(counts, dict):
            continue
        zeros = []
        for category in POI_FILTERS:
            count = counts.get(category)
            if type(count) is not int or count < 0:
                issues.append(f"{city_id}: comptage {category} manquant ou invalide")
                continue
            values[category].append((city_id, count))
            if count == 0:
                zeros.append(category)
        if len(zeros) >= 2:
            zero_clusters[city_id] = zeros

    for point, frequency in coordinates.items():
        if frequency > 1:
            issues.append(f"Coordonnées identiques : {point} ({frequency} destinations)")

    statistics = {}
    for category, samples in values.items():
        if len(samples) < 2:
            continue
        stats = distribution([count for _, count in samples])
        log_low, log_high = stats["log_tukey_bounds_as_counts"]
        raw_low, raw_high = stats["raw_tukey_bounds"]
        stats["log_flags"] = [
            {"id": city_id, "count": count, "side": "low" if count < log_low else "high"}
            for city_id, count in sorted(samples, key=lambda item: (item[1], item[0]))
            if count < log_low or count > log_high
        ]
        stats["raw_flags"] = [
            {"id": city_id, "count": count}
            for city_id, count in sorted(samples, key=lambda item: (item[1], item[0]))
            if count < raw_low or count > raw_high
        ]
        statistics[category] = stats

    return {
        "destination_count": len(cities),
        "geonames_export_checked": geonames is not None,
        "integrity_issues": issues,
        "missing_pbf_urls": missing_provenance,
        "pbf_providers": dict(providers),
        "statistics": statistics,
        "two_or_more_zero_categories": zero_clusters,
    }


def audit_pbf_scenarios(cities, directory):
    by_id = {city["id"]: city for city in cities}
    results = {}
    errors = {}
    for filename, members in PBF_SCENARIOS.items():
        centers = {}
        for city_id, alternatives in members.items():
            city = by_id[city_id]
            centers[city_id] = (city["latitude"], city["longitude"])
            centers.update(alternatives)
        try:
            counts = count_extract_pois_many(directory / filename, centers)
        except (RuntimeError, OSError, ValueError) as exc:
            errors[filename] = str(exc)
            continue
        for city_id, alternatives in members.items():
            baseline = counts[city_id]
            results[city_id] = {
                "extract": filename,
                "baseline_reproduced": baseline == by_id[city_id]["osm"]["counts"],
                "baseline_counts": baseline,
                "alternatives": {
                    label: {"coordinates": location, "counts": counts[label]}
                    for label, location in alternatives.items()
                },
            }
    return results, errors


def main():
    parser = argparse.ArgumentParser(description="Auditer le catalogue VibnGo en lecture seule")
    parser.add_argument("--geonames-export", type=Path, help="Archive GeoNames cities500.zip")
    parser.add_argument("--pbf-dir", type=Path, help="Dossier des extraits du test de sensibilité")
    args = parser.parse_args()
    data = DATA_FILE.read_bytes()
    cities = json.loads(data, object_pairs_hook=unique_keys)
    reference = json.loads(REFERENCE_FILE.read_bytes(), object_pairs_hook=unique_keys)
    geonames = (
        read_city_export(args.geonames_export, {city["geonames_id"] for city in reference["destinations"]})
        if args.geonames_export is not None else None
    )
    result = audit(cities, reference, geonames)
    result["dataset_sha256"] = hashlib.sha256(data).hexdigest()
    if args.pbf_dir is not None and not result["integrity_issues"]:
        result["pbf_scenarios"], result["pbf_errors"] = audit_pbf_scenarios(cities, args.pbf_dir)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return bool(result["integrity_issues"] or result.get("pbf_errors"))


if __name__ == "__main__":
    raise SystemExit(main())
