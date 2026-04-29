#!/usr/bin/env bash
# Iteratively backfills historical B3 COTAHIST data year by year.
# Usage: ./backfill_historical.sh [START_YEAR] [END_YEAR]
set -euo pipefail

REPO="/opt/ciano-stack/b3-options-bruin"
BRUIN="$HOME/.local/bin/bruin"
START_YEAR="${1:-2025}"
END_YEAR="${2:-2015}"

cd "$REPO"

echo "=== Backfill: $START_YEAR down to $END_YEAR ==="

for year in $(seq "$START_YEAR" -1 "$END_YEAR"); do
    echo ""
    echo "=== [$year] Free memory: $(free -h | awk '/^Mem:/ {print $4}') ==="
    echo "=== [$year] Starting raw ingestion ==="
    B3_YEAR=$year "$BRUIN" run assets/raw/raw_b3_cotahist_yearly.py || {
        echo "=== [$year] FAILED — logging and continuing ==="
        echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) FAILED year=$year" \
            >> "$REPO/logs/backfill_errors.log"
        continue
    }
    echo "=== [$year] Done ==="
    sleep 10
done

echo ""
echo "=== All years attempted. Rebuilding staging and marts ==="
"$BRUIN" run . --full-refresh
echo "=== Backfill complete ==="
