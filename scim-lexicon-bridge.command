#!/bin/zsh
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"
export PYTHONPATH="$DIR/src"
/usr/bin/python3 -m scim_lexicon_bridge.cli "$@"
