#!/usr/bin/env bash
# Redraws the live SVGs on the `output` branch, then points README.md at the
# new drawings. The branch always holds a single commit; --force-with-lease
# makes concurrent runs retry instead of overwriting each other.
set -euo pipefail
URL="https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}.git"
ok=0
for attempt in 1 2 3 4 5 6; do
  rm -rf out
  if git clone -q --depth 1 --branch output "$URL" out 2>/dev/null; then
    base="$(git -C out rev-parse HEAD)"
  else
    git init -q -b output out && git -C out remote add origin "$URL"; base=""
  fi
  rm -f out/robot-*.svg out/robot-state.json
  OUT_DIR=out python3 .github/live/contrib_map.py
  OUT_DIR=out python3 .github/live/lidar_scan.py
  OUT_DIR=out python3 .github/live/ros_graph.py
  OUT_DIR=out python3 .github/live/scope.py
  OUT_DIR=out python3 .github/live/autopilot.py
  OUT_DIR=out python3 .github/live/fetch_card.py
  cd out
  git checkout -q --orphan next
  git add -A
  git -c user.name="github-actions[bot]" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" commit -q -m "Redraw live images"
  if git push -q --force-with-lease="output:${base}" origin next:output; then cd ..; ok=1; break; fi
  cd ..; sleep $((RANDOM % 6 + 2))
done
[ "$ok" = 1 ] || { echo "could not publish after retries" >&2; exit 1; }

# GitHub caches README images by URL. Each image link carries ?v=<hash of the
# drawing>, so the link (and the README) only changes when the drawing does,
# for example when my contributions or pushes change. Also refresh the
# Lately block that lives in the README itself.
for attempt in 1 2 3 4 5; do
  git fetch -q origin main && git checkout -q -B main origin/main
  for b in live-map scan rosgraph scope autopilot fetch; do
    h="$(cat out/${b}-*.svg | sha1sum | cut -c1-10)"
    sed -i -E "s#(/output/${b}-[a-z]+-[a-z]+\.svg)(\?v=[0-9a-z]+)?#\1?v=${h}#g" README.md
  done
  python3 .github/live/readme_blocks.py || true
  git diff --quiet README.md && exit 0
  git -c user.name="github-actions[bot]" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" commit -q -m "Refresh live images" README.md
  git push -q origin main && exit 0
  sleep $((RANDOM % 5 + 2))
done
echo "could not refresh the README" >&2
exit 1
