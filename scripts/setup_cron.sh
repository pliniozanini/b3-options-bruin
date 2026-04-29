#!/usr/bin/env bash
# Sets up a daily cron job to run the B3 Options Intelligence pipeline.
# The job runs at 01:00 BRT from Tuesday to Saturday (capturing previous day's close).
set -euo pipefail

REPO="/opt/ciano-stack/b3-options-bruin"
BRUIN="$HOME/.local/bin/bruin"
LOG="$REPO/logs/daily_cron.log"

# Ensure logs directory exists
mkdir -p "$REPO/logs"

CRON_CMD="cd $REPO && B3_DATE=\$(TZ=America/Sao_Paulo date -d 'yesterday' +\%d\%m\%Y) $BRUIN run assets/raw/raw_b3_cotahist_daily.py >> $LOG 2>&1 && $BRUIN run . >> $LOG 2>&1"
CRON_LINE="0 1 * * 1-5 $CRON_CMD"

echo "Installing cron line:"
echo "$CRON_LINE"
echo ""

(crontab -l 2>/dev/null | grep -v 'b3-options-bruin' || true; echo "$CRON_LINE") | crontab -

echo "=== Installed. Current crontab: ==="
crontab -l
