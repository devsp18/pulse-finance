#!/usr/bin/env bash
# PULSE — regenerates every computed output from scratch, in order, so every
# number on the dashboard traces back to a script that was actually run.
set -euo pipefail

cd "$(dirname "$0")/model"

echo "== 1/5 Building 3-year base-case model =="
python3 build_model.py

echo
echo "== 2/5 Building scenarios (base / upside / downside) =="
python3 scenarios.py

echo
echo "== 3/5 Running sensitivity analysis =="
python3 sensitivity.py

echo
echo "== 4/5 Running backtest / forecast-error check =="
python3 backtest.py

echo
echo "== 5/5 Bundling dashboard data =="
python3 build_dashboard_data.py

echo
echo "Done. Open dashboard/index.html, or run: streamlit run streamlit_app.py"
