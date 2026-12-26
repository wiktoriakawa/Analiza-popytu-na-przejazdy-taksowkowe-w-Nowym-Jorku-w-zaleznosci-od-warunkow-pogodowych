#!/usr/bin/env python3
"""Profil pobranych danych: schematy kursów między latami, jakość kursów i pogody.

Użycie: python3 scripts/profile_data.py   (wymaga pyarrow, patrz requirements.txt)
"""
import datetime as dt
import json
import sys
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"


def count(mask) -> int:
    return pc.sum(pc.cast(pc.fill_null(mask, False), pa.int64())).as_py() or 0


def show(label: str, n: int, total: int) -> None:
    print(f"  {label:32} {n:>9,} ({100 * n / total:5.2f}%)")


def compare_schemas(files: dict) -> None:
    schemas = {name: pq.ParquetFile(p).schema_arrow for name, p in files.items()}
    columns = []
    for s in schemas.values():
        columns += [c for c in s.names if c not in columns]
    print("== Schematy kursów")
    print(f"  {'kolumna':24}" + "".join(f"{n:>14}" for n in schemas))
    for c in columns:
        types = [str(s.field(c).type) if c in s.names else "-" for s in schemas.values()]
        mark = "  <- różnica" if len(set(types)) > 1 else ""
        print(f"  {c:24}" + "".join(f"{t:>14}" for t in types) + mark)


def profile_trips(name: str, path: Path) -> None:
    year, month = int(name[:4]), int(name[5:7])
    t = pq.read_table(path)
    n = t.num_rows
    pickup, dropoff = t["tpep_pickup_datetime"], t["tpep_dropoff_datetime"]
    start = dt.datetime(year, month, 1)
    end = dt.datetime(year + month // 12, month % 12 + 1, 1)
    minutes = pc.divide(pc.cast(pc.subtract(dropoff, pickup), pa.int64()), 60_000_000)
    dist, fare, total = t["trip_distance"], t["fare_amount"], t["total_amount"]
    zones = [t["PULocationID"], t["DOLocationID"]]

    print(f"\n== Kursy {name}: {n:,} wierszy")
    print(f"  data odbioru min/max: {pc.min(pickup).as_py()} / {pc.max(pickup).as_py()}")
    show("odbiór poza miesiącem", count(pc.or_(pc.less(pickup, pa.scalar(start)), pc.greater_equal(pickup, pa.scalar(end)))), n)
    show("zwrot przed odbiorem", count(pc.less(minutes, 0)), n)
    show("czas kursu = 0 min", count(pc.equal(minutes, 0)), n)
    show("czas kursu > 24 h", count(pc.greater(minutes, 1440)), n)
    show("dystans = 0", count(pc.equal(dist, 0)), n)
    show("dystans > 200 mil", count(pc.greater(dist, 200)), n)
    show("fare_amount <= 0", count(pc.less_equal(fare, 0)), n)
    show("total_amount <= 0", count(pc.less_equal(total, 0)), n)
    show("total_amount > 1000", count(pc.greater(total, 1000)), n)
    show("passenger_count null", t["passenger_count"].null_count, n)
    show("passenger_count = 0", count(pc.equal(t["passenger_count"], 0)), n)
    show("strefa poza 1-265 lub null", sum(c.null_count + count(pc.or_(pc.less(c, 1), pc.greater(c, 265))) for c in zones), 2 * n)
    print(f"  max dystans: {pc.max(dist).as_py()}, max total_amount: {pc.max(total).as_py()}")


def profile_weather(path: Path) -> None:
    d = json.load(open(path))
    h = d["hourly"]
    times = [dt.datetime.fromisoformat(x) for x in h["time"]]
    gaps = sum(b - a != dt.timedelta(hours=1) for a, b in zip(times, times[1:]))
    nulls = sum(v is None for k, col in h.items() if k != "time" for v in col)
    print(f"\n== Pogoda {path.name}: {d['timezone']}, {len(times)} godzin, "
          f"{h['time'][0]} -> {h['time'][-1]}, luki: {gaps}, null: {nulls}")
    for k in ("temperature_2m", "precipitation", "snowfall", "wind_speed_10m"):
        print(f"  {k:16} min={min(h[k])} max={max(h[k])}")
    rain = sum(x > 0 for x in h["precipitation"])
    print(f"  godziny z opadem: {rain} ({100 * rain / len(times):.1f}%)")


def main() -> int:
    trips = {p.stem.split("_")[-1]: p for p in sorted((RAW / "taxi").glob("yellow_tripdata_*.parquet"))}
    weather = sorted((RAW / "weather").glob("weather_*.json"))
    if not trips or not weather:
        print("Brak danych, najpierw uruchom skrypty download_*")
        return 1
    compare_schemas(trips)
    for name, path in trips.items():
        profile_trips(name, path)
    for path in weather:
        profile_weather(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
