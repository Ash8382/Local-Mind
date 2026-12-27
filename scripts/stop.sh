#!/usr/bin/env bash
# Stop all LocalMind services started by scripts/dev.sh.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LOGS="$ROOT/logs"

# Kill recorded process trees first, then sweep anything still on the ports
# (spring-boot:run spawns a java child that may outlive the mvnw wrapper).
for name in agent backend frontend; do
  pidfile="$LOGS/$name.pid"
  if [ -f "$pidfile" ]; then
    pid=$(cat "$pidfile")
    pkill -P "$pid" 2>/dev/null || true
    kill "$pid" 2>/dev/null || true
    rm -f "$pidfile"
  fi
done

for port in 3000 8080 8000; do
  lsof -ti:"$port" | xargs kill 2>/dev/null || true
done

echo "LocalMind 서비스를 종료했습니다."
