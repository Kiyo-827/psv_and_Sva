#!/usr/bin/env bash
# Create/use a Python virtual environment and run both PSV and Sva calculations.
# Usage:
#   bash run.sh [path/to/knet.csv] [common options for psv.py / Sva.py]
# Example (WSL/Ubuntu):
#   bash run.sh './input/KNG00220110311144721/KNG00220110311144721/knet/csv/KNG0021103111446.csv'
#   bash run.sh './input/.../record.csv' --period-min 6 --period-max 10 --period-step 0.2
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/venv"
OUTPUT_DIR="$SCRIPT_DIR/output"
DEFAULT_INPUT="$SCRIPT_DIR/input/KNG00220110311144721/KNG00220110311144721/knet/csv/KNG0021103111446.csv"

if [[ $# -ge 1 && "$1" != --* ]]; then
  CSV_FILE="$1"
  shift
else
  CSV_FILE="$DEFAULT_INPUT"
fi

# Accept the .\input\... notation used in Windows examples as well.
CSV_FILE="${CSV_FILE//\\//}"
if [[ "$CSV_FILE" != /* ]]; then
  CSV_FILE="$SCRIPT_DIR/$CSV_FILE"
fi

if [[ ! -f "$CSV_FILE" ]]; then
  echo "ERROR: Input CSV not found: $CSV_FILE" >&2
  echo "Usage: bash run.sh '/path/to/K-NET.csv' [--period-min 6 --period-max 10 ...]" >&2
  exit 1
fi
for file in psv.py Sva.py; do
  if [[ ! -f "$SCRIPT_DIR/$file" ]]; then
    echo "ERROR: $SCRIPT_DIR/$file not found (place run.sh, psv.py, Sva.py together)." >&2
    exit 1
  fi
done

mkdir -p "$OUTPUT_DIR"
if [[ ! -x "$VENV_DIR/bin/python" ]]; then
  echo "[setup] Creating virtual environment: $VENV_DIR"
  python3 -m venv "$VENV_DIR"
fi
PYTHON="$VENV_DIR/bin/python"

if ! "$PYTHON" -c 'import numpy, scipy, matplotlib, eqsig' >/dev/null 2>&1; then
  echo "[setup] Installing required packages into venv (first run only) ..."
  "$PYTHON" -m pip install numpy scipy matplotlib eqsig
fi

echo "[1/2] Calculating PSV ..."
"$PYTHON" "$SCRIPT_DIR/psv.py" "$CSV_FILE" --output-dir "$OUTPUT_DIR" "$@"

echo "[2/2] Calculating absolute velocity response Sva ..."
"$PYTHON" "$SCRIPT_DIR/Sva.py" "$CSV_FILE" --output-dir "$OUTPUT_DIR" "$@"

echo "Done. Figures and CSV files: $OUTPUT_DIR"
