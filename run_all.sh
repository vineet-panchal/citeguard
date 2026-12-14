#!/bin/bash
# Runs both CiteGuard experiments end to end. Safe to re-run: finished model calls are cached in results/cache.
set -e
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt
.venv/bin/python -m pytest -q
echo "== Pilot (20 passages): stops here if replies come back empty or cut off"
.venv/bin/python pilot_check.py
echo "== Experiment 1: checkers on 635 passages"
.venv/bin/python -m citeguard bench
.venv/bin/python -m citeguard score > /dev/null
echo "== Experiment 2: drafting"
.venv/bin/python -m citeguard draft
.venv/bin/python -m citeguard review-drafts
.venv/bin/python -m citeguard summarize-drafts > /dev/null
.venv/bin/python scripts/export_site.py
echo "== Done. Results in results/main/RESULTS.md and results/drafts/summary.json"
