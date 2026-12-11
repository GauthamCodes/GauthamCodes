#!/usr/bin/env bash
# Redraws the live SVGs on the `output` branch. The branch always holds a
# single commit; --force-with-lease makes concurrent runs retry instead of
# overwriting each other (important for the robot game state).
set -euo pipefail
MODE="$1"   # live | robot
URL="https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}.git"
ok=0
for attempt in 1 2 3 4 5 6; do
  rm -rf out
  if git clone -q --depth 1 --branch output "$URL" out 2>/dev/null; then
    base="$(git -C out rev-parse HEAD)"
  else
    git init -q -b output out && git -C out remote add origin "$URL"; base=""
  fi
  if [ "$MODE" = live ]; then
    OUT_DIR=out python3 .github/live/contrib_map.py
    OUT_DIR=out python3 .github/live/grid_robot.py
    OUT_DIR=out REPLY_FILE=/dev/null python3 .github/live/robot_game.py
  else
    OUT_DIR=out REPLY_FILE=reply.txt python3 .github/live/robot_game.py
  fi
  cd out
  git checkout -q --orphan next
  git add -A
  git -c user.name="github-actions[bot]" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" commit -q -m "Redraw ($MODE)"
  if git push -q --force-with-lease="output:${base}" origin next:output; then cd ..; ok=1; break; fi
  cd ..; sleep $((RANDOM % 6 + 2))
done
[ "$ok" = 1 ] || { echo "could not publish after retries" >&2; exit 1; }

# GitHub caches README images by URL, so a new drawing can take a while to
# appear. Bump the ?v= stamp on this mode's image URLs in README.md so the
# profile shows the new picture straight away. Also refresh the text blocks
# (last drivers, latest activity) that live in the README itself.
case "$MODE" in live) PAT='(live-map|grid)'; MSG='live map' ;; *) PAT='(robot)'; MSG='robot game' ;; esac
V="$(date +%s)"
for attempt in 1 2 3 4 5; do
  git fetch -q origin main && git checkout -q -B main origin/main
  sed -i -E "s#(/output/${PAT}-[a-z]+-[a-z]+\.svg)(\?v=[0-9]+)?#\1?v=${V}#g" README.md
  STATE=out/robot-state.json python3 .github/live/readme_blocks.py || true
  git diff --quiet README.md && exit 0
  git -c user.name="github-actions[bot]" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" commit -q -m "Refresh ${MSG} image" README.md
  git push -q origin main && exit 0
  sleep $((RANDOM % 5 + 2))
done
echo "could not refresh the README stamp" >&2
