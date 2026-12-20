#!/usr/bin/env bash
# Pobiera miesięczne pliki Parquet z TLC Trip Record Data.
# Użycie: scripts/download_taxi.sh [typ] [rok_od] [rok_do]
#   typ: yellow (domyślnie) | green | fhvhv
# Przykład (tylko jeden miesiąc do testów): MONTHS="1" scripts/download_taxi.sh yellow 2024 2024
set -euo pipefail

TYPE="${1:-yellow}"
FROM="${2:-2019}"
TO="${3:-2025}"
MONTHS="${MONTHS:-1 2 3 4 5 6 7 8 9 10 11 12}"
BASE="https://d37ci6vzurychx.cloudfront.net/trip-data"
OUT="$(cd "$(dirname "$0")/.." && pwd)/data/raw/taxi"
mkdir -p "$OUT"

for y in $(seq "$FROM" "$TO"); do
  for m in $MONTHS; do
    mm=$(printf "%02d" "$m")
    f="${TYPE}_tripdata_${y}-${mm}.parquet"
    if [ -s "$OUT/$f" ]; then echo "[skip] $f"; continue; fi
    code=$(curl -s -o /dev/null -w "%{http_code}" -I "$BASE/$f")
    if [ "$code" != "200" ]; then echo "[brak] $f (HTTP $code) – plik jeszcze nieopublikowany?"; continue; fi
    echo "[pobieram] $f"
    curl -fSL --retry 3 -o "$OUT/$f.part" "$BASE/$f"
    mv "$OUT/$f.part" "$OUT/$f"
  done
done
echo "Gotowe: $OUT"
