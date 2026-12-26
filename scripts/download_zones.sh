#!/usr/bin/env bash
# Pobiera słownik stref taksówkowych (265 stref).
set -euo pipefail
OUT="$(cd "$(dirname "$0")/.." && pwd)/data/raw/zones"
mkdir -p "$OUT"
curl -fSL -o "$OUT/taxi_zone_lookup.csv" "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv"
echo "Gotowe: $OUT/taxi_zone_lookup.csv ($(wc -l < "$OUT/taxi_zone_lookup.csv") linii)"
