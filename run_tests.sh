#!/usr/bin/env bash
#
# Uruchamia testy projektu z czytelnym podsumowaniem w terminalu.
#
# Użycie:
#   ./run_tests.sh
#   ./run_tests.sh -k profiler
#   ./run_tests.sh tests/test_cleaner.py -v
#
# Dodatkowe argumenty są przekazywane bezpośrednio do pytest.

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
    printf "${BLUE}${BOLD}  │              testy jednostkowe i GUI                     │${RESET}\n"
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

if ! "$PYTHON_BIN" -c "import pytest" >/dev/null 2>&1; then
   fail "Brakuje pytest. Zainstaluj zależności: python -m pip install -r requirements.txt"
fi

print_banner
printf "${CYAN}  Interpreter:${RESET} %s\n" "$("$PYTHON_BIN" --version 2>&1)"
printf "${CYAN}  Katalog:${RESET}     %s\n" "$SCRIPT_DIR"
printf "${DIM}  Uruchamiam: python -m pytest --cov=src/data_quality_studio${RESET}\n\n"

LOG_FILE="$(mktemp "${TMPDIR:-/tmp}/dqs-tests.XXXXXX.log")"
trap 'rm -f "$LOG_FILE"' EXIT

START_SECONDS=$SECONDS
set +e
"$PYTHON_BIN" -m pytest \
    --color=yes \
    --cov=src/data_quality_studio \
    --cov-report=term-missing:skip-covered \
    --durations=5 \
    "$@" 2>&1 | tee "$LOG_FILE"
STATUS=${PIPESTATUS[0]}
set -e

DURATION=$((SECONDS - START_SECONDS))

# Wyciągnij najważniejsze informacje z wyjścia pytest (bez kodów ANSI).
CLEAN_LOG="$(sed $'s/\033\\[[0-9;]*[A-Za-z]//g' "$LOG_FILE")"
RESULT_LINE="$(printf '%s\n' "$CLEAN_LOG" \
    | grep -E '[0-9]+ (passed|failed|error|errors|skipped)' \
    | tail -n 1 \
    | sed -E 's/^[=[:space:]]+//; s/[=[:space:]]+$//' || true)"
COVERAGE="$(printf '%s\n' "$CLEAN_LOG" | awk '/^TOTAL/ {print $NF}' | tail -n 1 || true)"

[[ -n "$RESULT_LINE" ]] || RESULT_LINE="brak wyniku testów"
[[ -n "$COVERAGE" ]] || COVERAGE="niedostępne"

printf '\n'
if [[ $STATUS -eq 0 ]]; then
    printf "${GREEN}${BOLD}  ╭──────────────────────────────────────────────────────────╮${RESET}\n"
    printf "${GREEN}${BOLD}  │  ✔ WSZYSTKIE TESTY ZALICZONE                             │${RESET}\n"
    printf "${GREEN}${BOLD}  ╰──────────────────────────────────────────────────────────╯${RESET}\n"
else
    printf "${RED}${BOLD}  ╭──────────────────────────────────────────────────────────╮${RESET}\n"
    printf "${RED}${BOLD}  │  ✖ TESTY NIE PRZESZŁY — sprawdź raport powyżej           │${RESET}\n"
    printf "${RED}${BOLD}  ╰──────────────────────────────────────────────────────────╯${RESET}\n"
fi

printf "  ${CYAN}Wynik:${RESET}      %s\n" "$RESULT_LINE"
printf "  ${CYAN}Pokrycie:${RESET}   %s\n" "$COVERAGE"
printf "  ${CYAN}Czas:${RESET}       %s s\n\n" "$DURATION"

exit "$STATUS"
