#!/bin/sh
set -eu

img="$1"
name=b10-api

run() {
  docker run -d --name "$name" --restart unless-stopped \
    -p 127.0.0.1:8000:8000 "$1"
}

health() {
  curl -fsS --retry 10 --retry-connrefused \
    --retry-max-time 30 --max-time 2 http://127.0.0.1:8000/healthz
}

docker pull "$img"
old=$(docker inspect --type=container -f '{{.Image}}' "$name" 2>/dev/null || true)
if [ -n "$old" ]; then
  docker rm -f "$name"
fi

if run "$img" && health; then
  exit 0
fi

docker rm -f "$name" 2>/dev/null || true
if [ -n "$old" ]; then
  run "$old"
  health
fi
exit 1
