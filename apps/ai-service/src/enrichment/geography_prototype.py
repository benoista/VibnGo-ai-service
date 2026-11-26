import argparse
import hashlib
import json
from pathlib import Path

from pyproj import CRS, Transformer
from shapely import from_wkt, make_valid, prepare, transform, union_all
from shapely.geometry import shape

from src.enrichment.import_destinations import DATA_FILE
from src.enrichment.osm import POI_FILTERS
from src.enrichment.osm_extract import radius_area, scan_extract

CONFIG_FILE = Path(__file__).with_name("geography_prototype_config.json")
POI_SIGNALS = {
    **POI_FILTERS,
    "cafes": ("amenity", ("cafe",)),
    "marches": ("amenity", ("marketplace",)),
    "alimentation_locale": ("shop", ("bakery", "greengrocer", "convenience")),
}
SURFACE_TAGS = {
    "green": {("leisure", "park"), ("leisure", "garden"), ("leisure", "nature_reserve"),
              ("natural", "wood"), ("landuse", "forest")},
    "residential": {("landuse", "residential")},
    "water_mapped": {("natural", "water")},
    "beach": {("natural", "beach")},
}
GREEN_PRIVATE = {"private", "no", "customers"}
GREEN_PUBLIC = {"yes", "permissive", "public"}


def digest(path):
    value = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def read_zones(path, spec):
    data = json.loads(path.read_text(encoding="utf-8"))
    groups = {}
    geometry_field = spec.get("wkt_field")
    for feature in data if geometry_field else data["features"]:
        props = feature if geometry_field else feature["properties"]
        zone_id = str(props[spec["id_field"]]).strip()
        name = str(props[spec["name_field"]]).strip()
        if spec.get("selected") and zone_id not in spec["selected"]:
            continue
        geometry = make_valid(
            from_wkt(props[geometry_field]) if geometry_field else shape(feature["geometry"])
        )
        if geometry.is_empty or geometry.geom_type not in ("Polygon", "MultiPolygon"):
            raise ValueError(f"Géométrie polygonale invalide ({zone_id})")
        if zone_id in groups:
            raise ValueError(f"Zone en double ({zone_id})")
        groups[zone_id] = {"label": name, "roles": spec["roles"].get(zone_id, []), "geometry": geometry}
    required = set(spec.get("selected", [])) | spec["roles"].keys()
    if required - groups.keys() or not groups:
        raise ValueError(f"Zones introuvables ({sorted(required - groups.keys())})")
    return groups


def collect(pbf, city, zones, land_mask=None):
    baseline = radius_area(city["latitude"], city["longitude"])
    envelope = union_all([zone["geometry"] for zone in zones.values()])
    geometries = [baseline, envelope, *(zone["geometry"] for zone in zones.values())]
    local_crs = CRS.from_proj4(
        f"+proj=laea +lat_0={city['latitude']} +lon_0={city['longitude']} "
        "+datum=WGS84 +units=m +no_defs"
    )
    project = Transformer.from_crs("EPSG:4326", local_crs, always_xy=True).transform
    areas = [make_valid(transform(geometry, project, interleaved=False)) for geometry in geometries]
    for area in areas:
        prepare(area)
    land = [] if land_mask is None else [geometry.intersection(land_mask) for geometry in geometries]
    land_areas = [
        transform(part, project, interleaved=False).area / 1_000_000 for part in land
    ]

    measured = geometries + [part for part in land if not part.is_empty]
    land_indices = {}
    for index, part in enumerate(land):
        if not part.is_empty:
            land_indices[index] = len(geometries) + len(land_indices)
    counts = [{key: set() for key in POI_SIGNALS} for _ in measured]
    surface_keys = ("green_public", "green_private", "green_unknown", "residential", "water_mapped", "beach")
    surfaces = [{key: [] for key in surface_keys} for _ in geometries]

    def record(indices, element_id, tags, geometry):
        for category, (key, values) in POI_SIGNALS.items():
            if tags.get(key) in values:
                for index in indices:
                    counts[index][category].add(element_id)
        if geometry.geom_type not in ("Polygon", "MultiPolygon"):
            return
        kinds = [
            kind for kind, filters in SURFACE_TAGS.items()
            if any(tags.get(key) == value for key, value in filters)
        ]
        if not kinds:
            return
        area = make_valid(transform(geometry, project, interleaved=False))
        for index in indices:
            if index >= len(areas):
                continue
            clipped = area if areas[index].covers(area) else area.intersection(areas[index])
            if clipped.is_empty:
                continue
            for kind in kinds:
                if kind == "green":
                    access = tags.get("access")
                    if access in GREEN_PRIVATE or tags.get("garden:type") in {"residential", "private"}:
                        kind = "green_private"
                    elif access in GREEN_PUBLIC:
                        kind = "green_public"
                    else:
                        kind = "green_unknown"
                surfaces[index][kind].append(clipped)

    wanted_tags = {
        (key, value) for key, values in POI_SIGNALS.values() for value in values
    } | set().union(*SURFACE_TAGS.values())
    scan_extract(pbf, measured, sorted(wanted_tags), record)

    def summarize(index):
        footprint = areas[index].area / 1_000_000
        result = {
            "area_km2": round(footprint, 4),
            "poi_counts": {key: len(items) for key, items in counts[index].items()},
            "poi_per_km2_footprint": {
                key: round(len(items) / footprint, 3) for key, items in counts[index].items()
            },
            "tagged_area_km2": {
                key: round(union_all(parts).area / 1_000_000, 4)
                for key, parts in surfaces[index].items()
            },
        }
        if land_mask is not None:
            land_area = land_areas[index]
            if land_area > footprint + 0.0001:
                raise RuntimeError("Surface terrestre supérieure à l’emprise")
            land_counts = {key: 0 for key in POI_SIGNALS}
            if index in land_indices:
                for key, items in counts[land_indices[index]].items():
                    if not items <= counts[index][key]:
                        raise RuntimeError(f"POI terrestres hors du périmètre ({key})")
                    land_counts[key] = len(items)
            result.update(
                land_area_km2=round(land_area, 4),
                land_poi_counts=land_counts,
                poi_per_km2_land=(
                    {key: round(value / land_area, 3) for key, value in land_counts.items()}
                    if land_area else None
                ),
            )
        return result

    summary = summarize(1)
    summary["zone_area_sum_minus_union_km2"] = round(
        (sum(area.area for area in areas[2:]) - areas[1].area) / 1_000_000, 4
    )
    summary["multiple_zone_memberships"] = {
        key: sum(len(zone[key]) for zone in counts[2:len(areas)]) - len(counts[1][key])
        for key in POI_SIGNALS
    }
    if any(value < 0 for value in summary["multiple_zone_memberships"].values()):
        raise RuntimeError("Incohérence entre l’union et les zones")
    if land_mask is not None:
        summary["land_zone_area_sum_minus_union_km2"] = round(
            sum(land_areas[2:]) - land_areas[1], 4
        )
        summary["land_multiple_zone_memberships"] = {
            key: sum(len(counts[index][key]) for i, index in land_indices.items() if i >= 2)
            - (len(counts[land_indices[1]][key]) if 1 in land_indices else 0)
            for key in POI_SIGNALS
        }
        if any(value < 0 for value in summary["land_multiple_zone_memberships"].values()):
            raise RuntimeError("Incohérence entre l’union terrestre et les zones")
    return {
        "baseline": summarize(0),
        "baseline_stored": city["osm"]["counts"],
        "envelope": summary,
        "zones": {
            zone_id: {
                "label": zone["label"], "roles": zone["roles"], **summarize(index),
            }
            for index, (zone_id, zone) in enumerate(zones.items(), start=2)
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, required=True, help="Fichiers PBF et GeoJSON locaux")
    parser.add_argument("--city", action="append", help="Limiter aux identifiants indiqués")
    args = parser.parse_args()
    config = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    if set(args.city or []) - config.keys():
        parser.error("Une ville demandée ne fait pas partie du pilote")
    cities = {city["id"]: city for city in json.loads(DATA_FILE.read_text(encoding="utf-8"))}
    result = {}
    for city_id, spec in config.items():
        if args.city and city_id not in args.city:
            continue
        boundary = args.input_dir / spec["boundary"]
        pbf = args.input_dir / spec["pbf"]
        result[city_id] = {
            "boundary_source": spec["boundary_source"],
            "envelope_scope": spec["scope"],
            "boundary_sha256": digest(boundary),
            "pbf_sha256": digest(pbf),
            **collect(pbf, cities[city_id], read_zones(boundary, spec)),
        }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
