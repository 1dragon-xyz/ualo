#!/bin/sh
set -eu
REPO_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec python3 /home/anhdhnguyen/code/onedragon/os/check_repo.py \
  --repo "$REPO_DIR" \
  --name uzalo \
  --tier public \
  --cmd 'python3 -m unittest discover -s tests -p "test_*.py"' \
  "$@"
