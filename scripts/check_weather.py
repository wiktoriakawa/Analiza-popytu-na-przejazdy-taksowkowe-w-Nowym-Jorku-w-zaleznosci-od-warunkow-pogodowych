"""Sprawdza pogodę zapisaną przez NiFi w HDFS.

Użycie: spark-submit --master local[2] scripts/check_weather.py [ścieżka]
"""
import sys

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

path = sys.argv[1] if len(sys.argv) > 1 else "/data/weather"

spark = SparkSession.builder.appName("check_weather").getOrCreate()
spark.sparkContext.setLogLevel("ERROR")

# 1. Wczytanie
df = spark.read.parquet(path)
df.printSchema()
df.orderBy("time_utc").show(3, truncate=False)

bledy = 0


def sprawdz(opis, wynik, oczekiwane):
    global bledy
    ok = wynik == oczekiwane
    bledy += not ok
    print(f"[{'OK' if ok else 'BŁĄD'}] {opis}: {wynik} (oczekiwane {oczekiwane})")


# 2. Komplet godzin: 5 lat po 8760 h + 2 lata przestępne (2020, 2024) po 8784 h
sprawdz("liczba wierszy 2019-2025", df.count(), 61368)
sprawdz("unikalne godziny UTC", df.select("time_utc").distinct().count(), 61368)
sprawdz("wiersze bez czasu lokalnego", df.filter(F.col("time_local").isNull()).count(), 0)

# 3. Strefa czasowa: zimą NYC = UTC-5, latem UTC-4
for utc, lokalny in [
    ("2024-01-15T12:00", "2024-01-15 07:00:00"),
    ("2024-07-01T12:00", "2024-07-01 08:00:00"),
]:
    wiersz = df.filter(F.col("time_utc") == utc).select("time_local").first()
    sprawdz(f"{utc} UTC w Nowym Jorku", wiersz and wiersz[0], lokalny)

# 4. Zmiana czasu: marcowa doba ma 23 godziny, listopadowa 25
for dzien, godzin in [("2024-03-10", 23), ("2024-11-03", 25)]:
    n = df.filter(F.col("time_local").startswith(dzien)).count()
    sprawdz(f"liczba godzin {dzien}", n, godzin)

spark.stop()
print("Wszystko się zgadza." if bledy == 0 else f"Liczba błędów: {bledy}")
sys.exit(1 if bledy else 0)
