#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")"/.. && pwd)"
VENV_DIR="${VENV_DIR:-$ROOT_DIR/.venv}"

if [ ! -d "$VENV_DIR" ]; then
  echo "[ERREUR] environnement virtuel introuvable dans $VENV_DIR" >&2
  echo "        Lance d'abord ./scripts/setup.sh" >&2
  exit 1
fi

# shellcheck disable=SC1090
source "$VENV_DIR/bin/activate"
export PYTHONPATH="$ROOT_DIR/src"

python -m rpi_osc.cli --config "$ROOT_DIR/config.json" "$@"
