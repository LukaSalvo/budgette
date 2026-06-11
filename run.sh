#!/bin/bash
set -e
cd "$(dirname "$0")"

if [ ! -d "venv" ]; then
  echo "Creating virtual environment..."
  python3 -m venv venv
  venv/bin/pip install flask werkzeug --quiet
fi

if [ ! -f "budget.db" ]; then
  echo "Initialising database..."
  venv/bin/python -c "from app import init_db; init_db()"
  echo "Seeding demo data..."
  venv/bin/python seed.py
fi

echo ""
echo "  ╔═══════════════════════════════════╗"
echo "  ║  💰  Budgette  — port 5001        ║"
echo "  ║  http://localhost:5001            ║"
echo "  ║  Demo: demo@budgette.fr / demo    ║"
echo "  ╚═══════════════════════════════════╝"
echo ""
venv/bin/python app.py
