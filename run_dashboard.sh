#!/usr/bin/env bash
# Start the Flask dashboard at http://localhost:5000
# (run main.py first, or in another terminal, to generate live data).
# Usage: ./run_dashboard.sh
set -e
cd "$(dirname "$0")"
python3 dashboard.py
