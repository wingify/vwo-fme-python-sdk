#!/usr/bin/env bash
# Copyright 2024-2026 Wingify Software Pvt. Ltd.
#
# Tag the current version, build both brand wheels/sdists, and upload to PyPI.
# Skips if the tag already exists (safe for docs-only merges).
#
# Usage (CI — called by GitHub Actions):
#   ./scripts/release.sh
#
# Usage (local dry-run, no upload, no tag push):
#   DRY_RUN=1 ./scripts/release.sh

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

VERSION=$(python3 setup.py --version)
TAG="v${VERSION}"
DRY_RUN="${DRY_RUN:-0}"

echo "=== Version: ${VERSION} / Tag: ${TAG} ==="

# Skip if this version was already tagged on origin (e.g. docs-only merge after a release)
if git ls-remote --tags origin "${TAG}" | grep -q "refs/tags/${TAG}$"; then
  echo "Tag ${TAG} already exists on origin. Skipping release."
  exit 0
fi

# ---- Build first, tag and upload only after both brands succeed ----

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

if [ "${DRY_RUN}" = "1" ]; then
  echo "=== DRY_RUN: skipping tag push and twine upload ==="
  echo "Would upload:"
  echo "  ${vwo_sdist}"
  echo "  ${vwo_wheel}"
  echo "  ${wingify_sdist}"
  echo "  ${wingify_wheel}"
else
  # Upload to PyPI first — if this fails, no tag is pushed so re-run is safe
  echo "=== Uploading to PyPI ==="
  twine upload "${vwo_sdist}" "${vwo_wheel}" "${wingify_sdist}" "${wingify_wheel}"

  # Tag only after successful upload
  if [ -n "${CI:-}" ]; then
    git config user.name "github-actions[bot]"
    git config user.email "github-actions[bot]@users.noreply.github.com"
  fi

  # Delete stale local tag if it exists (e.g. from a previous failed attempt)
  if git tag -l "${TAG}" | grep -q "${TAG}"; then
    echo "Removing stale local tag ${TAG}"
    git tag -d "${TAG}"
  fi

  git tag -a "${TAG}" -m "Release ${VERSION}"
  git push origin "${TAG}"
  echo "=== Pushed tag ${TAG} ==="
fi

# Clean up build artifacts
rm -rf dist/ build/ *.egg-info 2>/dev/null || true

echo "=== Release ${VERSION} done ==="
