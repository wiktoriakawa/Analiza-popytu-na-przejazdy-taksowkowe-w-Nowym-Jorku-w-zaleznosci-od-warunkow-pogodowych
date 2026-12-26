# Przepływy NiFi

## Pogoda → HDFS

Wejście: `data/raw/weather/weather_<rok>.json` (Open-Meteo, czas UTC).
Wyjście: `/data/weather/weather_<rok>.parquet` w HDFS, jeden wiersz na godzinę.
Definicja przepływu: [`nifi/flows/weather.json`](../nifi/flows/weather.json).

```
ListFile → FetchFile → JoltTransformJSON → UpdateRecord → UpdateAttribute → PutHDFS
```

| Procesor | Po co |
|---|---|
| ListFile + FetchFile | Czyta każdy plik raz i nie kasuje źródła |
| JoltTransformJSON | Zamienia tablice równoległe (`time`, `temperature_2m`, ...) na jeden rekord na godzinę; specyfikacja w [`nifi/jolt/weather_flatten.json`](../nifi/jolt/weather_flatten.json) |
| UpdateRecord | Dodaje `time_local` (strefa `America/New_York`) i zapisuje rekordy jako Parquet |
| UpdateAttribute | Zmienia rozszerzenie nazwy pliku na `.parquet` |
| PutHDFS | Zapisuje do `/data/weather`, nadpisuje istniejące pliki |

### Decyzje

- `time_utc` zostaje obok `time_local`, bo tylko czas UTC jest unikalny. 3 listopada 2024 godzina 01:00 czasu lokalnego występuje w pogodzie dwa razy, więc przed złączeniem z kursami trzeba ją zredukować do jednego wiersza. Inaczej kursy z tej godziny się podwoją.
- Dane nie są partycjonowane po roku: to 7 małych plików, a plik z danego roku UTC zawiera też kilka godzin poprzedniego roku czasu lokalnego.

### Sprawdzenie

```bash
spark-submit --master local[2] scripts/check_weather.py
```

Skrypt sprawdza komplet godzin, przeliczenie strefy zimą i latem oraz doby ze zmianą czasu (23 i 25 godzin).
