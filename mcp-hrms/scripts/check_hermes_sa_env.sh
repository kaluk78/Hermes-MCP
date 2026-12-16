#!/usr/bin/env bash
set -euo pipefail
ENV_FILE="${HOME}/.hermes/.env"
if [[ ! -f "$ENV_FILE" ]]; then
  echo "hermes_env_file=missing"
  exit 0
fi
line="$(grep -E '^GOOGLE_SERVICE_ACCOUNT_FILE=' "$ENV_FILE" || true)"
if [[ -z "$line" ]]; then
  echo "hermes_sa_var=missing"
  exit 0
fi
echo "hermes_sa_var=set"
val="${line#GOOGLE_SERVICE_ACCOUNT_FILE=}"
val="${val%\"}"
val="${val#\"}"
val="${val%\'}"
val="${val#\'}"
echo "path_len=${#val}"
if [[ -f "$val" ]]; then
  echo "file_exists=yes"
elif [[ "$val" == /mnt/* ]]; then
  echo "file_exists=no"
else
  # Windows path: check via /mnt/e/...
  win="$val"
  if [[ "$win" =~ ^[A-Za-z]:\\ ]]; then
    drive="$(echo "${win:0:1}" | tr '[:upper:]' '[:lower:]')"
    rest="${win:3}"
    rest="${rest//\\//}"
    mapped="/mnt/${drive}/${rest}"
    echo "mapped_wsl_check=1"
    if [[ -f "$mapped" ]]; then
      echo "file_exists_via_mnt=yes"
    else
      echo "file_exists_via_mnt=no"
      echo "note=Hermes MCP uses Windows python.exe so Windows path is OK if that process can read it"
    fi
  else
    echo "file_exists=unknown_style"
  fi
fi
