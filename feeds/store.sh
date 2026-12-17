#!/bin/sh
# The feeds store command. Settings of this machine (library path, Python) come from feeds/env.sh.
ROOT=$(cd "$(dirname "$0")/.." && pwd)
[ -f "$ROOT/feeds/env.sh" ] && . "$ROOT/feeds/env.sh"
cd "$ROOT" || exit 1
exec "${FEEDS_PYTHON:-python3}" feeds/store.py "$@"
