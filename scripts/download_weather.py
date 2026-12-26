#!/usr/bin/env python3
"""Pobiera godzinową pogodę dla Nowego Jorku z Open-Meteo (CC BY 4.0, wymagana atrybucja).

Użycie: python3 scripts/download_weather.py [rok_od] [rok_do]
Czas w UTC, zamiana na czas lokalny NYC w NiFi.
Wynik: data/raw/weather/weather_<rok>.json
"""
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

LAT, LON = 40.71, -74.01
HOURLY = "temperature_2m,precipitation,snowfall,wind_speed_10m,weather_code"
URL = "https://archive-api.open-meteo.com/v1/archive"
OUT = Path(__file__).resolve().parent.parent / "data" / "raw" / "weather"


def fetch_year(year: int) -> dict:
    params = {
        "latitude": LAT,
        "longitude": LON,
        "start_date": f"{year}-01-01",
        "end_date": f"{year}-12-31",
        "hourly": HOURLY,
        "timezone": "UTC",
    }
    url = f"{URL}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": "bigdata-taxi-weather-student-project"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)


def main() -> int:
    year_from = int(sys.argv[1]) if len(sys.argv) > 1 else 2019
    year_to = int(sys.argv[2]) if len(sys.argv) > 2 else 2025
    OUT.mkdir(parents=True, exist_ok=True)
    for year in range(year_from, year_to + 1):
        target = OUT / f"weather_{year}.json"
        if target.exists() and target.stat().st_size > 0:
            print(f"[skip] {target.name}")
            continue
        for attempt in range(1, 4):
            try:
                data = fetch_year(year)
                break
            except Exception as exc:
                print(f"[błąd] {year} próba {attempt}: {exc}")
                time.sleep(5 * attempt)
        else:
            print(f"[porażka] {year}")
            return 1
        n = len(data.get("hourly", {}).get("time", []))
        target.write_text(json.dumps(data))
        print(f"[ok] {target.name}: {n} rekordów godzinowych")
        time.sleep(1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
