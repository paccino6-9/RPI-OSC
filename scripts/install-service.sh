#!/usr/bin/env bash
# Install or update the rpi-osc systemd service for automatic startup.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.. && pwd)"
VENV_DIR="${VENV_DIR:-$ROOT_DIR/.venv}"
SERVICE_NAME="${SERVICE_NAME:-rpi-osc}"
PROFILE="keyboard_default"
CONFIG_PATH="$ROOT_DIR/config.json"
DEVICE_PATH=""
SYSTEM_USER="$(id -un)"
SYSTEM_GROUP="$(id -gn "$SYSTEM_USER")"

usage() {
  cat <<'USAGE'
Usage: ./scripts/install-service.sh [options]
Options:
  --profile NAME         Profil défini dans config.json (défaut: keyboard_default)
  --device PATH          Périphérique à verrouiller (/dev/input/eventX)
  --config PATH          Fichier de configuration à utiliser
  --user USERNAME        Compte système qui exécutera le service
  --service-name NAME    Nom du service systemd (défaut: rpi-osc)
  -h, --help             Afficher cette aide

Exemple :
  ./scripts/install-service.sh --device /dev/input/event4
USAGE
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --profile)
      PROFILE="$2"; shift 2 ;;
    --device)
      DEVICE_PATH="$2"; shift 2 ;;
    --config)
      CONFIG_PATH="$2"; shift 2 ;;
    --user)
      SYSTEM_USER="$2"; SYSTEM_GROUP="$(id -gn "$SYSTEM_USER")"; shift 2 ;;
    --service-name)
      SERVICE_NAME="$2"; shift 2 ;;
    -h|--help)
      usage; exit 0 ;;
    *)
      echo "Option inconnue: $1" >&2
      usage
      exit 1 ;;
  esac
done

if [[ ! -d "$VENV_DIR" ]]; then
  echo "[ERREUR] venv introuvable ($VENV_DIR). Lance d'abord ./scripts/setup.sh" >&2
  exit 1
fi

CONFIG_ABS="$(cd "$ROOT_DIR" && realpath "$CONFIG_PATH")"
if [[ ! -f "$CONFIG_ABS" ]]; then
  echo "[ERREUR] Fichier de configuration introuvable: $CONFIG_PATH" >&2
  exit 1
fi

EXEC_CMD="source $VENV_DIR/bin/activate && export PYTHONPATH=$ROOT_DIR/src && python -m rpi_osc.cli --config $CONFIG_ABS run --profile $PROFILE"
if [[ -n "$DEVICE_PATH" ]]; then
  EXEC_CMD+=" --device $DEVICE_PATH"
fi

SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"

echo "[+] Installation du service systemd $SERVICE_NAME"

tmpfile="$(mktemp)"
cat >"$tmpfile" <<EOF
[Unit]
Description=rpi-osc bridge service (${PROFILE})
After=network.target

[Service]
Type=simple
WorkingDirectory=$ROOT_DIR
ExecStart=/bin/bash -lc '$EXEC_CMD'
Restart=on-failure
User=$SYSTEM_USER
Group=$SYSTEM_GROUP

[Install]
WantedBy=multi-user.target
EOF

if ! command -v sudo >/dev/null 2>&1; then
  echo "[ERREUR] sudo introuvable. Exécute ce script avec un compte ayant sudo." >&2
  rm -f "$tmpfile"
  exit 1
fi

sudo mv "$tmpfile" "$SERVICE_FILE"
sudo chown root:root "$SERVICE_FILE"
sudo chmod 644 "$SERVICE_FILE"

sudo systemctl daemon-reload
sudo systemctl enable "$SERVICE_NAME"
sudo systemctl restart "$SERVICE_NAME"

echo "✅ Service installé et démarré."
echo "   sudo systemctl status $SERVICE_NAME"

