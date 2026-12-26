#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
case "${1:-play}" in
  play) page=game/index.html ;;
  original) page=results/from-scratch/index.html ;;
  --help|-h)
    echo 'Usage: ./s_start_lab.sh [play|original]'
    echo 'Open the verified game or the original from-scratch experiment.'
    exit 0 ;;
  *) echo 'Expected play or original' >&2; exit 2 ;;
esac
exec "${PRISMA_BROWSER:-xdg-open}" "$PWD/$page"
