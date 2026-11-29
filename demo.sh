#!/usr/bin/env bash
# Palate one command demo.
# Runs catalog validation, the full test suite, and one full fixture
# profile end to end. Pass --serve to start the web server afterwards.
set -e
cd "$(dirname "$0")"

echo "== Validating catalog =="
python3 scripts/validate_catalog.py

echo ""
echo "== Running tests =="
python3 -m unittest discover tests

echo ""
echo "== Fixture profile end to end =="
python3 scripts/demo_fixture.py

echo ""
echo "Demo complete. Start the app with: python3 server.py"
echo "Then open http://127.0.0.1:8000 in a browser."

if [ "${1:-}" = "--serve" ]; then
  echo ""
  echo "== Starting server =="
  exec python3 server.py
fi
