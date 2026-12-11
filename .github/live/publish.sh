#!/usr/bin/env bash
# Redraws the live SVGs on the `output` branch. The branch always holds a
# single commit; --force-with-lease makes concurrent runs retry instead of
# overwriting each other (important for the robot game state).
set -euo pipefail
MODE="$1"   # live | robot
URL="https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}.git"
for attempt in 1 2 3 4 5 6; do
  rm -rf out
  if git clone -q --depth 1 --branch output "$URL" out 2>/dev/null; then
    base="$(git -C out rev-parse HEAD)"
  else
    git init -q -b output out && git -C out remote add origin "$URL"; base=""
  fi
  if [ "$MODE" = live ]; then
    OUT_DIR=out python3 .github/live/contrib_map.py
    OUT_DIR=out REPLY_FILE=/dev/null python3 .github/live/robot_game.py
  else
    OUT_DIR=out REPLY_FILE=reply.txt python3 .github/live/robot_game.py
  fi
  cd out
  git checkout -q --orphan next
  git add -A
  git -c user.name="github-actions[bot]" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" commit -q -m "Redraw ($MODE)"
  if git push -q --force-with-lease="output:${base}" origin next:output; then cd ..; exit 0; fi
  cd ..; sleep $((RANDOM % 6 + 2))
done
echo "could not publish after retries" >&2; exit 1
