#!/bin/bash
# usage: playtest/v6_run.sh v6_script.py [args]
# Serves a pinned export of commit 366a960 (git archive -> /home/claude/okh_v6), because the working tree
# kept moving during the v4 session. Scripts and screenshots stay in playtest/.
ROOT=${ROOT:-/home/claude/okh_v6}
PORT=${PORT:-8767}
if [ ! -f "$ROOT/index.html" ]; then mkdir -p "$ROOT" && (cd /home/claude/roguelike-scrapyard && git archive 366a960 | tar -x -C "$ROOT"); fi
cd "$ROOT"
python3 -m http.server $PORT >/dev/null 2>&1 &
SRV=$!
for i in $(seq 1 30); do curl -s -o /dev/null http://localhost:$PORT/index.html && break; sleep 0.2; done
cd /home/claude/roguelike-scrapyard/playtest
GAME_URL=http://localhost:$PORT/index.html timeout ${T:-900} python3 -I "$@"
RC=$?
kill $SRV
exit $RC
