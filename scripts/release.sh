#!/usr/bin/env bash
# Copyright 2024-2026 Wingify Software Pvt. Ltd.
#
# Build both brand wheels/sdists and publish them to PyPI.
# Create the release tag on master before running CI release.
# The GitHub Release is created by the CI workflow after this script succeeds.
#
#   vwo-fme-python-sdk      <- SDK_BRAND=vwo
#   wingify-fme-python-sdk  <- SDK_BRAND=wingify
#
# Usage (CI — called by GitHub Actions):
#   ./scripts/release.sh
#
# Usage (local dry-run, no PyPI upload):
#   DRY_RUN=1 ./scripts/release.sh

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

DRY_RUN="${DRY_RUN:-0}"
CONSTANTS_FILE="wingify/constants/Constants.py"

VWO_NAME="vwo-fme-python-sdk"
WINGIFY_NAME="wingify-fme-python-sdk"
VERSION=$(python3 setup.py --version)
TAG="v${VERSION}"

echo "=== Version: ${VERSION} (expected tag: ${TAG}) ==="
echo "=== ${VWO_NAME}=${VERSION} / ${WINGIFY_NAME}=${VERSION} ==="

if [[ "${VERSION}" == *-* ]]; then
  echo "ERROR: Refusing to release non-stable version ${VERSION}"
  exit 1
fi

CODE_VERSION=$(python3 - <<'PY'
import ast
from pathlib import Path

source = Path("wingify/constants/Constants.py").read_text(encoding="utf-8")
module = ast.parse(source)
for node in module.body:
    if isinstance(node, ast.ClassDef) and node.name == "Constants":
        for item in node.body:
            if isinstance(item, ast.Assign):
                for target in item.targets:
                    if isinstance(target, ast.Name) and target.id == "sdk_meta":
                        meta = ast.literal_eval(item.value)
                        print(meta.get("version", ""))
                        raise SystemExit(0)
print("")
PY
)
if [ "${CODE_VERSION}" != "${VERSION}" ]; then
  echo "ERROR: Version mismatch: setup.py=${VERSION} ${CONSTANTS_FILE}=${CODE_VERSION}"
  exit 1
fi

if ! grep -q "^## \[${VERSION}\]" CHANGELOG.md; then
  echo "ERROR: CHANGELOG.md has no '## [${VERSION}]' entry"
  exit 1
fi

is_on_pypi() {
  python3 - "$1" "${VERSION}" <<'PY'
import json
import sys
import urllib.error
import urllib.request

name, version = sys.argv[1], sys.argv[2]
url = f"https://pypi.org/pypi/{name}/{version}/json"
try:
    with urllib.request.urlopen(url, timeout=30) as response:
        data = json.load(response)
except urllib.error.HTTPError:
    sys.exit(1)
except Exception:
    sys.exit(1)

sys.exit(0 if data.get("info", {}).get("version") == version else 1)
PY
}

# ---- Build first, publish only after both brands succeed ----

./scripts/build_wheels.sh

# setuptools 58 uses hyphens in sdist names; newer setuptools uses underscores.
vwo_sdist=$(ls dist/vwo*${VERSION}*.tar.gz)
wingify_sdist=$(ls dist/wingify*${VERSION}*.tar.gz)
vwo_wheel=$(ls dist/vwo*${VERSION}*.whl)
wingify_wheel=$(ls dist/wingify*${VERSION}*.whl)

if [ ! -f "${vwo_sdist}" ] || [ ! -f "${wingify_sdist}" ] || [ ! -f "${vwo_wheel}" ] || [ ! -f "${wingify_wheel}" ]; then
  echo "ERROR: Expected wheel and sdist for both brands not found:"
  ls -la dist/
  exit 1
fi

publish_brand() {
  local name="$1"
  local sdist="$2"
  local wheel="$3"

  # PyPI rejects duplicate filenames; skip a brand that is already published so a retry is safe.
  if is_on_pypi "${name}"; then
    echo "=== ${name}@${VERSION} already on PyPI — skipping ==="
    return
  fi

  if [ "${DRY_RUN}" = "1" ]; then
    echo "=== DRY_RUN: would publish ${name}@${VERSION} ==="
    echo "  ${sdist}"
    echo "  ${wheel}"
  else
    echo "=== Publishing ${name}@${VERSION} ==="
    twine upload "${sdist}" "${wheel}"
  fi
}

# Wingify first, then VWO — same order as the Java SDK.
publish_brand "${WINGIFY_NAME}" "${wingify_sdist}" "${wingify_wheel}"
publish_brand "${VWO_NAME}" "${vwo_sdist}" "${vwo_wheel}"

# Clean up build artifacts
rm -rf dist/ build/ *.egg-info 2>/dev/null || true

echo "=== Release ${VERSION} done ==="
