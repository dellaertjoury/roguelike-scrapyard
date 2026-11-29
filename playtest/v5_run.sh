#!/bin/bash
# usage: playtest/v5_run.sh v5_script.py [args]
# Serves a pinned export of commit 253e3de (git archive -> /home/claude/okh_v5), because the working tree
# kept moving during the v4 session. Scripts and screenshots stay in playtest/.
ROOT=${ROOT:-/home/claude/okh_v5}
PORT=${PORT:-8766}
if [ ! -f "$ROOT/index.html" ]; then mkdir -p "$ROOT" && (cd /home/claude/roguelike-scrapyard && git archive 253e3de | tar -x -C "$ROOT"); fi
cd "$ROOT"
python3 -m http.server $PORT >/dev/null 2>&1 &
SRV=$!
for i in $(seq 1 30); do curl -s -o /dev/null http://localhost:$PORT/index.html && break; sleep 0.2; done
cd /home/claude/roguelike-scrapyard/playtest
GAME_URL=http://localhost:$PORT/index.html timeout ${T:-900} python3 -I "$@"
RC=$?
kill $SRV
exit $RC
