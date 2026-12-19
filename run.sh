#!/bin/sh
# ./run.sh [stop] manages the local game. Study and preview run in the foreground.
set -e
cd "$(dirname "$0")"
mode=${1:-game}
container=spark-forest
stop_game() {
  if docker container inspect "$container" >/dev/null 2>&1; then
    docker stop --time 15 "$container" >/dev/null
    docker rm "$container" >/dev/null
  fi
}
case "$mode" in
  stop) stop_game; exit 0 ;;
  game|study|preview) ;;
  *) echo "Usage: $0 [stop|study|preview]" >&2; exit 2 ;;
esac
python3 scripts/prepare_pixi.py
[ -d node_modules ] || npm ci --ignore-scripts
npm run --silent build
if [ "$mode" = study ]; then
  exec python3 -Bu test/visual/preview.py
fi

# Both playable modes use the same image as the kernel tests. Check the
# mounted Python code and dependencies before stopping a local game.
image=spark-forest:2.4.0
if ! docker image inspect "$image" >/dev/null 2>&1; then
  docker build --platform linux/amd64 -t "$image" -t spark-forest .
fi
set -- --platform linux/amd64 --pull=never -w /forest
docker run --rm "$@" --network none -v "$PWD:/forest:ro" \
  "$image" python -B -c 'import feedback, game, kernel_runtime; print("Bonfires Memory Kernel", kernel_runtime.KERNEL_VERSION)'

if [ "$mode" = preview ]; then
  # Keep preview saves separate from the local game.
  port=${PREVIEW_PORT:-8797}
  mkdir -p state/pixi/save
  echo "Playable preview on http://127.0.0.1:$port"
  exec docker run --rm --name spark-pixi-preview "$@" \
    -p "127.0.0.1:$port:8787" -v "$PWD:/forest:ro" -v "$PWD/state/pixi/save:/forest/state" \
    "$image" python -Bu test/visual/preview.py play
fi

mkdir -p state
stop_game
docker run -d --name "$container" "$@" -p 127.0.0.1:8791:8787 -v "$PWD:/forest:ro" -v "$PWD/state:/forest/state" \
  "$image" python -u /forest/server.py >/dev/null
for _ in $(seq 1 120); do
  if docker logs "$container" 2>&1 | grep -q 'Spark Forest listening'; then
    python3 -B scripts/check_startup.py http://127.0.0.1:8791 --mode regular
    echo "Spark Forest on http://localhost:8791"
    exit 0
  fi
  docker ps -q -f "name=^/$container$" | grep -q . || { docker logs "$container" 2>&1 | grep -v -i warn | tail -8; exit 1; }
  sleep 1
done
echo "Spark Forest did not start"; exit 1
