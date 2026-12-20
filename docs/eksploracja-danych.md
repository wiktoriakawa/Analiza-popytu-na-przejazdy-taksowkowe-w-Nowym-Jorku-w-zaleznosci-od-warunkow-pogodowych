# Eksploracja danych

Próbka: styczeń 2019, 2024 i 2025 (kursy) oraz pogoda za całe 2019, 2024 i 2025.
Wyniki można odtworzyć poleceniem `python3 scripts/profile_data.py`.

## Źródła

| Dane | Źródło | Format |
|---|---|---|
| Kursy Yellow Taxi | NYC TLC, miesięczne pliki Parquet | `yellow_tripdata_YYYY-MM.parquet` |
| Pogoda godzinowa | Open-Meteo Historical Weather API (CC BY 4.0) | JSON, jeden plik na rok |
| Strefy | NYC TLC, słownik stref | `taxi_zone_lookup.csv`, 265 stref |

Słownik stref jest jeden dla wszystkich lat i pasuje do wszystkich trzech miesięcy:
`PULocationID` i `DOLocationID` zawsze mieszczą się w 1–265.

## Schemat kursów zmienia się między latami

| Kolumna | 2019 | 2024 | 2025 |
|---|---|---|---|
| `VendorID` | int64 | int32 | int32 |
| `passenger_count` | double | int64 | int64 |
| `RatecodeID` | double | int64 | int64 |
| `PULocationID`, `DOLocationID` | int64 | int32 | int32 |
| `store_and_fwd_flag` | string | large_string | large_string |
| `airport_fee` / `Airport_fee` | `airport_fee`, typ null | `Airport_fee`, double | `Airport_fee`, double |
| `cbd_congestion_fee` | brak | brak | double |

Reszta kolumn (czasy, dystans, kwoty, `payment_type`) jest taka sama.
Wspólny schemat ma 20 kolumn. Pola `passenger_count`, `RatecodeID`, `Airport_fee` i `cbd_congestion_fee` muszą dopuszczać null.

## Jakość kursów

| Problem | 2019-01 | 2024-01 | 2025-01 |
|---|---|---|---|
| Wierszy | 7 696 617 | 2 964 624 | 3 475 226 |
| Odbiór poza miesiącem | 537 | 18 | 22 |
| Zwrot przed odbiorem | 4 | 8 | 6 |
| Czas kursu = 0 min | 0,97% | 1,18% | 1,15% |
| Czas kursu > 24 h | 5 | 16 | 20 |
| Dystans = 0 | 0,72% | 2,04% | 2,62% |
| Dystans > 200 mil | 5 | 31 | 122 |
| `fare_amount` <= 0 | 0,13% | 1,29% | 4,19% |
| `total_amount` <= 0 | 0,11% | 1,21% | 1,83% |
| `passenger_count` null | 0,37% | 4,73% | 15,54% |
| `passenger_count` = 0 | 1,53% | 1,06% | 0,71% |

Co z tego wynika:

- Zdarzają się daty z kosmosu (2001, 2002, 2088) i wartości w rodzaju dystansu 312 722 mil lub kwoty 863 380 USD. Bez walidacji zepsują średnie.
- Pliki zawierają kursy z sąsiednich miesięcy (np. plik 2025-01 ma kursy z 31 grudnia 2024). Przy partycjonowaniu po miesiącu trzeba zdecydować, czy je odrzucać, czy partycjonować po dacie odbioru.
- Nulle w `passenger_count`, `RatecodeID` i `payment_type = 0` mają w każdym roku taką samą liczbę. Prawdopodobnie to te same wiersze, ale zgodności wiersz po wierszu nie sprawdzono.
- Odsetek braków i ujemnych opłat rośnie z roku na rok, więc odsetek odrzuceń będzie różny w poszczególnych latach.

Propozycja reguł walidacji (progi są przybliżeniem, nie wynikają z dokumentacji TLC):
data odbioru w oczekiwanym miesiącu, zwrot po odbiorze, czas kursu do 24 h, dystans od 0 (bez zera) do 200 mil, `fare_amount` > 0 i `total_amount` > 0.
`passenger_count` nie odrzucamy, bo analiza dotyczy liczby kursów.

## Jakość pogody

Każdy rok ma komplet godzin (8 760 dla 2019 i 2025, 8 784 dla 2024), bez luk, duplikatów i braków.
Wartości mają sensowne zakresy (temperatura od −17 do 40 °C, opad do 19,8 mm/h). Opad występuje w 14–18% godzin.

Pogoda w JSON ma postać tablic równoległych (`time`, `temperature_2m`, ...). Do przetwarzania trzeba ją rozwinąć w jeden rekord na godzinę.

## Strefa czasowa pogody

Pierwsze pobranie z `timezone=America/New_York` dawało etykiety czasu w stałym offsecie −5 h (każda doba miała 24 godziny, także 10 marca i 3 listopada). Kursy mają czas ścienny z przejściem na czas letni, więc od marca do listopada pogoda byłaby przesunięta o godzinę.

Sprawdzenie: dla 1 lipca etykieta `00:00` odpowiadała dokładnie 05:00 UTC, a nie 04:00.

Decyzja: pogoda jest pobierana w UTC, a na czas lokalny NYC przeliczamy ją w NiFi (strefa `America/New_York`). Po zamianie 10 marca ma 23 godziny, a 3 listopada 25.

Uwagi:
- Dla stycznia (czas zimowy) nie ma różnicy, problem dotyczy dopiero pełnych lat.
- 3 listopada godzina 01:00 czasu lokalnego występuje w kursach dwukrotnie, a pogoda ma jeden wiersz na tę godzinę. Wpływ jest pomijalny (ok. 0,01% danych), ale klucz złączenia to uwzględnia.
- Do pogody w czasie lokalnym na krańcach roku potrzeba pogody z sąsiednich lat.

## Do zrobienia

- Czy odrzucać kursy spoza miesiąca z nazwy pliku, czy partycjonować po dacie odbioru.
- Zatwierdzić progi walidacji.
