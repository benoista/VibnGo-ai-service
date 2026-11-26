import os
from io import TextIOWrapper
from pathlib import Path
from zipfile import ZipFile

import httpx
from dotenv import load_dotenv

load_dotenv()
GEONAMES_URL = "https://secure.geonames.org/searchJSON"
GEONAMES_GET_URL = "https://secure.geonames.org/getJSON"


def read_city_export(path: Path, geonames_ids: set[int]) -> dict[int, dict]:
    cities = {}
    with ZipFile(path) as archive, TextIOWrapper(archive.open("cities500.txt"), encoding="utf-8") as rows:
        for row in rows:
            fields = row.rstrip("\n").split("\t")
            geonames_id = int(fields[0])
            if geonames_id in geonames_ids and fields[6] == "P":
                cities[geonames_id] = {
                    "geonames_id": geonames_id,
                    "country_code": fields[8],
                    "latitude": float(fields[4]),
                    "longitude": float(fields[5]),
                    "population": int(fields[14]),
                }
    return cities


async def get_city(client: httpx.AsyncClient, geonames_id: int) -> dict:
    username = os.getenv("GEONAMES_USERNAME")
    if not username:
        raise ValueError("GEONAMES_USERNAME est manquant dans .env")

    response = await client.get(
        GEONAMES_GET_URL, params={"geonameId": geonames_id, "username": username}
    )
    response.raise_for_status()
    data = response.json()
    if "status" in data:
        raise ValueError(f"Erreur GeoNames (code {data['status'].get('value')})")
    if data["fcl"] != "P":
        raise ValueError("GeoNames ne classe pas cette entrée comme lieu peuplé")
    return {
        "geonames_id": data["geonameId"],
        "country_code": data["countryCode"],
        "latitude": float(data["lat"]),
        "longitude": float(data["lng"]),
        "population": data["population"],
    }


async def search_city(city_name: str, country_code: str):
    username = os.getenv("GEONAMES_USERNAME")

    if not username:
        raise ValueError("GEONAMES_USERNAME est manquant dans .env")

    params = {
        "name_equals": city_name,
        "country": country_code,
        "featureClass": "P",
        "maxRows": 10,
        "username": username
    }

    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.get(GEONAMES_URL, params=params)
        response.raise_for_status()

    data = response.json()

    if "status" in data:
        raise ValueError(
            f"Erreur GeoNames : {data['status'].get('message')}"
        )

    cities = data.get("geonames", [])

    if not cities:
        return None

    city = max(
        cities,
        key=lambda item: item.get("population", 0)
    )

    return {
        "id": f"{city_name.lower().replace(' ', '_')}_{country_code.lower()}",
        "geonames_id": city["geonameId"],
        "name": city["name"],
        "country": city["countryName"],
        "country_code": city["countryCode"],
        "latitude": float(city["lat"]),
        "longitude": float(city["lng"]),
        "population": city.get("population")
    }
