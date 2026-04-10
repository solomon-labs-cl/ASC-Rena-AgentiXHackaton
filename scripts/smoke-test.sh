#!/usr/bin/env bash
set -euo pipefail

BASE_WEB_URL="${BASE_WEB_URL:-http://localhost:3000}"
BASE_API_URL="${BASE_API_URL:-http://localhost:8000}"
BASE_QDRANT_URL="${BASE_QDRANT_URL:-http://localhost:6333}"
BASE_PROM_URL="${BASE_PROM_URL:-http://localhost:9090}"
BASE_GRAFANA_URL="${BASE_GRAFANA_URL:-http://localhost:3001}"

echo "Checking API health..."
curl --fail --silent "${BASE_API_URL}/health" >/dev/null

echo "Checking web..."
curl --fail --silent --head "${BASE_WEB_URL}" >/dev/null

echo "Checking Qdrant..."
curl --fail --silent "${BASE_QDRANT_URL}/readyz" >/dev/null

echo "Checking Prometheus..."
curl --fail --silent "${BASE_PROM_URL}/-/healthy" >/dev/null

echo "Checking Grafana..."
curl --fail --silent "${BASE_GRAFANA_URL}/api/health" >/dev/null

echo "Triggering featured issue..."
curl --fail --silent -X POST "${BASE_API_URL}/api/demo/scenarios/checkout-failure-screenshot/run" >/dev/null

echo "Smoke test passed."
