#!/usr/bin/env bash
# Start all LocalMind services (agent :8000, backend :8080, frontend :3000).
# Logs go to logs/*.log, PIDs to logs/*.pid. Stop with scripts/stop.sh.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LOGS="$ROOT/logs"
mkdir -p "$LOGS"

port_busy() { lsof -ti:"$1" >/dev/null 2>&1; }

if port_busy 8000 || port_busy 8080 || port_busy 3000; then
  echo "이미 실행 중인 서비스가 있습니다. 먼저 scripts/stop.sh 를 실행하세요." >&2
  exit 1
fi

if [ ! -f "$ROOT/agent/.env" ]; then
  echo "agent/.env 가 없습니다. .env.example 을 참고해 생성하세요." >&2
  exit 1
fi
if [ ! -x "$ROOT/agent/.venv/bin/python" ]; then
  echo "agent/.venv 가 없습니다. README의 에이전트 설정을 먼저 진행하세요." >&2
  exit 1
fi

echo "starting agent → logs/agent.log"
(cd "$ROOT/agent" && .venv/bin/python -m app.main) >"$LOGS/agent.log" 2>&1 &
echo $! >"$LOGS/agent.pid"

echo "starting backend → logs/backend.log"
(cd "$ROOT/backend" && ./mvnw spring-boot:run) >"$LOGS/backend.log" 2>&1 &
echo $! >"$LOGS/backend.pid"

echo "starting frontend → logs/frontend.log"
(cd "$ROOT/frontend" && pnpm dev) >"$LOGS/frontend.log" 2>&1 &
echo $! >"$LOGS/frontend.pid"

wait_port() {
  local port=$1 name=$2 tries=60
  while ! port_busy "$port"; do
    tries=$((tries - 1))
    if [ "$tries" -le 0 ]; then
      echo "$name 이(가) 뜨지 않았습니다. logs/ 를 확인하세요." >&2
      return 1
    fi
    sleep 1
  done
  echo "$name ready (:$port)"
}

wait_port 8000 agent
wait_port 8080 backend
wait_port 3000 frontend

echo
echo "LocalMind 실행 중 — http://localhost:3000"
echo "종료: scripts/stop.sh"
