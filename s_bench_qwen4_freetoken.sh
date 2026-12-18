#!/usr/bin/env bash
set -Eeuo pipefail
command -v python3 >/dev/null
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
exec python3 lib/benchmark.py "$@"
