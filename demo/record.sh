#!/bin/sh
# Builds Robin and records the README's demo GIFs (see demo/record.py).
# Usage: demo/record.sh [scene ...]
set -e
cd "$(dirname "$0")/.."
cargo build --locked -p robin
exec python3 demo/record.py "$@"
