#!/usr/bin/env bash
set -Eeuo pipefail
command -v python3 >/dev/null
exec python3 "$(dirname -- "${BASH_SOURCE[0]}")/lib/query_client.py" "$@"
