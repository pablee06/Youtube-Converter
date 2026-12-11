#!/bin/sh
set -eu

# Start the local PO-token provider. It is intentionally bound to loopback only.
deno run \
  --allow-env \
  --allow-net \
  --allow-ffi=/opt/bgutil/node_modules \
  --allow-read=/opt/bgutil/node_modules \
  /opt/bgutil/src/main.ts \
  --host 127.0.0.1 \
  --port 4416 &
POT_PID=$!

cleanup() {
  kill "$POT_PID" 2>/dev/null || true
  wait "$POT_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

# Do not accept downloads until the provider is actually ready.
i=0
while [ "$i" -lt 30 ]; do
  if curl -fsS http://127.0.0.1:4416/ping >/dev/null 2>&1; then
    echo "PO-token provider is ready."
    break
  fi
  if ! kill -0 "$POT_PID" 2>/dev/null; then
    echo "PO-token provider exited during startup." >&2
    wait "$POT_PID" || true
    exit 1
  fi
  sleep 1
  i=$((i + 1))
done

if [ "$i" -ge 30 ]; then
  echo "PO-token provider did not become ready within 30 seconds." >&2
  exit 1
fi

uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
