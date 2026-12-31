#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD_DIR="${GROW02_BUILD_DIR:-${REPO_ROOT}/tests/build}"

echo "==> [1/3] Building host-native C tests & firmware simulator..."
cmake -S "${REPO_ROOT}/tests" -B "${BUILD_DIR}"
cmake --build "${BUILD_DIR}" -j

echo "==> [2/3] Running C unit & integration test suite..."
"${BUILD_DIR}/test_grow02"

echo "==> [3/3] Validating KiCad 8 schematics, ERC netlist & BOM.csv..."
python3 "${REPO_ROOT}/hardware/scripts/validate_kicad.py"

echo "ALL HOST CHECKS PASSED."
