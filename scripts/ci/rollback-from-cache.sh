#!/usr/bin/env bash
# Restore a previously saved frontend bundle tarball (used by rollback job).
# Expects LKNF_TGZ to point to an existing tarball; extracts into ./dist-restore
set -euo pipefail

TGZ="${LKNF_TGZ:-lknf-frontend.tgz}"
OUT="${ROLLBACK_EXTRACT_DIR:-dist-restore}"

if [[ ! -f "$TGZ" ]]; then
  echo "No last-known-good bundle at $TGZ — nothing to restore." >&2
  exit 1
fi

rm -rf "$OUT"
mkdir -p "$OUT"
tar -xzf "$TGZ" -C "$OUT"
echo "Restored bundle to $OUT ($(du -sh "$OUT" | cut -f1))"
