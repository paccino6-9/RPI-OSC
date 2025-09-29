#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")"/.. && pwd)"
VENV_DIR="${VENV_DIR:-$ROOT_DIR/.venv}"
PYTHON_BIN="${PYTHON_BIN:-python3}"

if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  echo "[ERREUR] Python introuvable (binaire: $PYTHON_BIN)" >&2
  echo "        Ajuste la variable PYTHON_BIN ou installe python3." >&2
  exit 1
fi

if [ ! -d "$VENV_DIR" ]; then
  echo "[+] Création de l'environnement virtuel dans $VENV_DIR"
  "$PYTHON_BIN" -m venv "$VENV_DIR"
else
  echo "[i] Environnement virtuel déjà présent dans $VENV_DIR"
fi

# shellcheck disable=SC1090
source "$VENV_DIR/bin/activate"

python -m pip install --upgrade pip
python -m pip install -r "$ROOT_DIR/requirements.txt"

deactivate

echo
cat <<'MSG'
✅ Installation Python terminée.

Pour lancer l'outil :
  source "$VENV_DIR/bin/activate"
  ./scripts/run.sh run --profile keyboard_default

Le script ./scripts/run.sh positionne automatiquement PYTHONPATH et appelle la CLI.

🔧 Paquets système recommandés (à installer une seule fois) :
  sudo apt update && sudo apt install -y python3-venv python3-dev libevdev-dev build-essential
MSG
