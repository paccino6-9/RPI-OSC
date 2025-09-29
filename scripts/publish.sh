#!/usr/bin/env bash
# Initialise le dépôt git local et pousse vers le dépôt distant fourni.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")"/.. && pwd)"
cd "$ROOT_DIR"

REMOTE_URL_DEFAULT="git@github.com:paccino6-9/RPI-OSC.git"
REMOTE_URL="${1:-$REMOTE_URL_DEFAULT}"
BRANCH_NAME="main"
COMMIT_MSG="Initial commit"

if ! command -v git >/dev/null 2>&1; then
  echo "[ERREUR] git n'est pas installé." >&2
  exit 1
fi

if git rev-parse --git-dir >/dev/null 2>&1; then
  echo "[i] Dépôt git déjà initialisé."
else
  echo "[+] Initialisation du dépôt git dans $ROOT_DIR"
  git init
fi

if git symbolic-ref --quiet HEAD >/dev/null 2>&1; then
  CURRENT_BRANCH="$(git rev-parse --abbrev-ref HEAD)"
else
  CURRENT_BRANCH=""
fi

git branch -M "$BRANCH_NAME"

if git remote get-url origin >/dev/null 2>&1; then
  EXISTING_REMOTE="$(git remote get-url origin)"
  if [[ "$EXISTING_REMOTE" != "$REMOTE_URL" ]]; then
    echo "[i] Mise à jour du remote origin -> $REMOTE_URL"
    git remote set-url origin "$REMOTE_URL"
  else
    echo "[i] Remote origin déjà configuré." 
  fi
else
  echo "[+] Ajout du remote origin -> $REMOTE_URL"
  git remote add origin "$REMOTE_URL"
fi

if ! git config user.name >/dev/null 2>&1; then
  echo "[⚠️] git user.name non défini. Configure-le via : git config --global user.name \"Ton Nom\"" >&2
fi
if ! git config user.email >/dev/null 2>&1; then
  echo "[⚠️] git user.email non défini. Configure-le via : git config --global user.email \"toi@example.com\"" >&2
fi

git add .
if git diff --cached --quiet; then
  echo "[i] Aucun fichier à committer."
else
  echo "[+] Commit : $COMMIT_MSG"
  git commit -m "$COMMIT_MSG"
fi

echo "[+] Push vers $REMOTE_URL ($BRANCH_NAME)"
git push -u origin "$BRANCH_NAME"
