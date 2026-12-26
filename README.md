# NYC Taxi + pogoda – analiza wsadowa (Big Data)

Projekt na przedmiot Big Data: wpływ pogody na popyt na przejazdy taksówkowe w Nowym Jorku.

Stos: NiFi → Kafka → HDFS/Hive → Spark → HBase (+ Jupyter).

## Dane

| Dane | Źródło |
|---|---|
| Kursy Yellow Taxi (Parquet, miesięczne) | NYC TLC |
| Pogoda godzinowa (JSON, UTC) | Open-Meteo Historical Weather API, CC BY 4.0 |
| Słownik stref (CSV, 265 stref) | NYC TLC |

Opis, schematy i jakość danych: [docs/eksploracja-danych.md](docs/eksploracja-danych.md).

## Pobieranie danych

Próbka: styczeń z trzech lat, pogoda 2019–2025 (małe pliki) i słownik stref.

```bash
for y in 2019 2024 2025; do MONTHS="1" scripts/download_taxi.sh yellow $y $y; done
python3 scripts/download_weather.py 2019 2025
scripts/download_zones.sh
```

Pliki trafiają do `data/raw/` (poza gitem). Skrypty pomijają pliki, które już istnieją.
Bez `MONTHS` skrypt kursów pobiera wszystkie miesiące roku.

## Profil danych

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/profile_data.py
```

## Stan prac

- [x] Pobranie próbki danych
- [x] Eksploracja schematów i jakości
- [x] NiFi: pogoda → HDFS ([opis](docs/nifi_flows.md))
- [ ] NiFi: kursy i strefy
- [ ] Kafka
- [ ] HDFS / Hive
- [ ] Spark
- [ ] HBase
- [ ] Testy funkcjonalne
- [ ] Raport
