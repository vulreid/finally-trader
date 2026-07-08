#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../backend"
poetry run pytest
cd ../frontend
npm run build
