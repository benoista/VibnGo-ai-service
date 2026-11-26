import argparse
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from pyproj import CRS

from src.enrichment.geography_batch import run_city, save_json
from src.enrichment.geography_prototype import digest
from src.enrichment.import_destinations import DATA_FILE


def run_lot(workers, lot, catalog, pbf_dir, land_file, land_digest, output_dir):
    pending = {key: spec for key, spec in lot.items() if not spec.get("blocked_reason")}
    results = {
        key: {"state": "blocked", "reason": spec["blocked_reason"]}
        for key, spec in lot.items() if spec.get("blocked_reason")
    }
    for attempt in (1, 2):
        if not pending:
            break
        with ProcessPoolExecutor(max_workers=workers if attempt == 1 else 1) as executor:
            futures = {
                executor.submit(
                    run_city, key, catalog[key], spec, pbf_dir, land_file, land_digest, output_dir
                ): key for key, spec in pending.items()
            }
            pending = {}
            for task in as_completed(futures):
                key = futures[task]
                try:
                    state, quality = task.result()
                    results[key] = {"state": state, "quality": quality, "attempt": attempt}
                except Exception as exc:
                    results[key] = {"state": "failed", "reason": f"{type(exc).__name__}: {exc}", "attempt": attempt}
                    pending[key] = lot[key]
                print(f"{key} {results[key]['state']} (tentative {attempt})", flush=True)
    return {key: results[key] for key in lot}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest-dir", type=Path, required=True)
    parser.add_argument("--pbf-dir", type=Path, required=True)
    parser.add_argument("--land-shapefile", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers doit être positif")

    manifests = {
        path.stem: json.loads(path.read_text(encoding="utf-8"))
        for path in sorted(args.manifest_dir.glob("lot-*.json"))
    }
    if not manifests or any(not 10 <= len(lot) <= 15 for lot in manifests.values()):
        parser.error("Les manifestes lot-*.json doivent contenir entre 10 et 15 destinations")
    catalog = {row["id"]: row for row in json.loads(DATA_FILE.read_text(encoding="utf-8"))}
    ids = [key for lot in manifests.values() for key in lot]
    if len(ids) != len(set(ids)) or set(ids) - catalog.keys():
        parser.error("Les manifestes contiennent une ville inconnue ou répétée")
    land_file = args.land_shapefile
    if not CRS.from_wkt(land_file.with_suffix(".prj").read_text()).equals(
        CRS.from_epsg(4326), ignore_axis_order=True
    ):
        parser.error("Le masque terrestre doit utiliser WGS84")
    mask_hashes = {ext: digest(land_file.with_suffix(ext)) for ext in (".shp", ".shx", ".dbf", ".prj")}
    land_digest = hashlib.sha256(json.dumps(mask_hashes, sort_keys=True).encode()).hexdigest()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    report = {}
    for lot_id, lot in manifests.items():
        print(f"{lot_id}, {len(lot)} destinations", flush=True)
        jobs = run_lot(args.workers, lot, catalog, args.pbf_dir, land_file, land_digest, args.output_dir)
        save_json(args.output_dir / f"{lot_id}-rapport.json", {"lot": lot_id, "jobs": jobs})
        report.update(jobs)
    save_json(args.output_dir / "collecte-rapport.json", {"jobs": report, "land_file_sha256": mask_hashes})
    return any(job["state"] in {"blocked", "failed"} for job in report.values())


if __name__ == "__main__":
    raise SystemExit(main())
