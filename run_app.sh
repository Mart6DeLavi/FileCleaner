#!/usr/bin/env bash
#
# Uruchamia aplikację Data Quality & Visualization Studio.
#
# Użycie:
#   ./run_app.sh
#
# Opcjonalnie można wskazać interpreter:
#   PYTHON_BIN=/ścieżka/do/python ./run_app.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

RESET='\033[0m'
BOLD='\033[1m'
BLUE='\033[38;5;75m'
CYAN='\033[38;5;81m'
GREEN='\033[38;5;77m'
YELLOW='\033[38;5;221m'
RED='\033[38;5;203m'
DIM='\033[2m'

print_banner() {
    printf '\n'
    printf "${BLUE}${BOLD}  ┌──────────────────────────────────────────────────────────┐${RESET}\n"
    printf "${BLUE}${BOLD}  │        DATA QUALITY & VISUALIZATION STUDIO               │${RESET}\n"
    printf "${BLUE}${BOLD}  │                 uruchamianie aplikacji                   │${RESET}\n"
    printf "${BLUE}${BOLD}  └──────────────────────────────────────────────────────────┘${RESET}\n"
    printf '\n'
}

fail() {
    printf "${RED}${BOLD}  ✖ %s${RESET}\n\n" "$1" >&2
    exit 1
}

# Preferuj lokalne środowisko wirtualne, jeśli istnieje.
if [[ -f ".venv/bin/activate" ]]; then
    # shellcheck disable=SC1091
    source ".venv/bin/activate"
    printf "${DIM}  Używam środowiska wirtualnego: .venv${RESET}\n"
elif [[ -f "venv/bin/activate" ]]; then
    # shellcheck disable=SC1091
    source "venv/bin/activate"
    printf "${DIM}  Używam środowiska wirtualnego: venv${RESET}\n"
fi

PYTHON_BIN="${PYTHON_BIN:-python3}"

command -v "$PYTHON_BIN" >/dev/null 2>&1 \
    || fail "Nie znaleziono interpretera Pythona. Zainstaluj Python 3.11+."

print_banner

if ! "$PYTHON_BIN" -c "import customtkinter" >/dev/null 2>&1; then
   fail "Brakuje biblioteki CustomTkinter. Zainstaluj zależności: python -m pip install -r requirements.txt"
fi

printf "${CYAN}  Interpreter:${RESET} %s\n" "$("$PYTHON_BIN" --version 2>&1)"
printf "${CYAN}  Katalog:${RESET}     %s\n" "$SCRIPT_DIR"
printf "${DIM}  Zamykanie okna aplikacji kończy skrypt.${RESET}\n\n"

set +e
"$PYTHON_BIN" main.py "$@"
STATUS=$?
set -e

if [[ $STATUS -eq 0 ]]; then
    printf "\n${GREEN}${BOLD}  ✔ Aplikacja zakończyła pracę poprawnie.${RESET}\n\n"
else
    printf "\n${RED}${BOLD}  ✖ Aplikacja zakończyła się kodem %s.${RESET}\n\n" "$STATUS" >&2
fi

exit "$STATUS"
