# LocalMind — 개발 노트

모노레포 구조:

- `agent/` — Python FastAPI 로컬 에이전트 (파일 스캔, 파싱, 청킹, 임베딩, LangGraph RAG). 127.0.0.1:8000에만 바인딩, 모든 API는 `Authorization: Bearer $AGENT_SHARED_SECRET` 필요.
- `backend/` — Spring Boot 4 / Java 17 / Maven (`./mvnw`). JWT 인증, 문서 메타데이터 API, 에이전트 프록시.
- `frontend/` — Next.js 16 (App Router, Turbopack 기본) + TypeScript + Tailwind v4 + TanStack Query + Zustand.
- `db/init/` — PostgreSQL+pgvector 스키마. **스키마는 SQL이 소유** — backend는 `ddl-auto=validate`만 사용.

## 명령어

- Agent: `cd agent && pip install -e ".[dev]" && python -m app.main`
- Agent 테스트: `cd agent && .venv/bin/python -m pytest tests/`
- Backend 테스트: `cd backend && ./mvnw test`
- Backend 빌드: `cd backend && ./mvnw -DskipTests package`
- Frontend 테스트: `cd frontend && pnpm test`
- 기능 추가 시 해당 스택의 테스트를 함께 작성하고 실행한다
- Frontend: `cd frontend && pnpm dev` / `pnpm build` / `pnpm lint`
- 인프라: `docker compose up -d postgres redis`

## 주의

- Next.js 16은 breaking change 다수 — 코드 작성 전 `frontend/node_modules/next/dist/docs/` 참조 (async request APIs 필수, middleware→proxy 등).
- 임베딩 모델 e5 계열은 query/passage prefix 필요 — `app/config.py`의 `embedding_*_prefix` 설정으로 관리.
- `document_chunks.embedding`은 `vector(768)` — 모델 변경 시 `EMBEDDING_DIM`과 스키마 컬럼을 함께 수정.
- 프론트 dev workspace는 고정 UUID `00000000-0000-0000-0000-000000000001` (`db/init/002_seed.sql`).
