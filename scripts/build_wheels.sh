#!/usr/bin/env bash
# Copyright 2024-2026 Wingify Software Pvt. Ltd.
#
# Build brand-specific wheels and source distributions from the same codebase.
#
# Usage:
#   ./scripts/build_wheels.sh
#
# Outputs (names may use hyphens or underscores depending on setuptools):
#   dist/vwo-fme-python-sdk-<version>.tar.gz
#   dist/vwo_fme_python_sdk-<version>-py3-none-any.whl
#   dist/wingify-fme-python-sdk-<version>.tar.gz
#   dist/wingify_fme_python_sdk-<version>-py3-none-any.whl
#
# Wheels bake the package name into METADATA, so pip never re-runs setup.py.
# Each sdist also ships a sdk_brand marker so a source install keeps the
# correct name when SDK_BRAND is unset (TTS-4197).

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

MARKER="${ROOT}/sdk_brand"

cleanup_marker() {
  rm -f "${MARKER}"
}
trap cleanup_marker EXIT

rm -rf dist/ build/ *.egg-info wingify.egg-info vwo.egg-info 2>/dev/null || true
cleanup_marker

build_brand() {
  local brand="$1"
  echo "=== Building ${brand} wheel and sdist ==="

  printf '%s\n' "${brand}" > "${MARKER}"
  rm -rf build/ *.egg-info 2>/dev/null || true
  SDK_BRAND="${brand}" python3 setup.py sdist bdist_wheel
}

build_brand vwo
build_brand wingify
cleanup_marker

echo "=== Done ==="
ls -la dist/
