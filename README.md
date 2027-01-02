# LocalMind

웹 기반 개인 파일 검색 엔진 — 로컬 에이전트가 내 컴퓨터의 문서를 색인하고,
자연어 질문에 문서 내용을 근거로 답변하는 개인용 AI 지식 검색 서비스.

## 아키텍처

```
사용자 ──► Next.js (frontend, :3000)
              │
              ├──► Spring Boot API (backend, :8080) ──► PostgreSQL+pgvector / Redis
              │        users, workspaces, auth(JWT), document metadata
              │
              └──► Python Local Agent (agent, 127.0.0.1:8000)
                       file scanner → parsers → chunker → embedder
                       → pgvector store → LangGraph RAG → LLM
```

- **frontend/** — Next.js 16, TypeScript, Tailwind, TanStack Query, Zustand, SSE 스트리밍
- **backend/** — Spring Boot 4 (Java 17), Spring Security + JWT, Spring Data JPA
- **agent/** — Python FastAPI, LangGraph, sentence-transformers 로컬 임베딩
- **db/init/** — PostgreSQL + pgvector 스키마 및 dev seed

## 실행

### 원커맨드 실행 (권장)

```bash
scripts/dev.sh    # 에이전트+백엔드+프론트 동시 기동, 로그는 logs/
scripts/stop.sh   # 전체 종료
```

### 컨테이너 실행 (전체 스택)

```bash
docker compose --profile full up --build   # postgres+redis+backend+agent+frontend
```

`full` 프로파일을 붙이면 앱까지 한 번에 뜹니다. 컨테이너 에이전트는 호스트 파일에 접근할 수 없으므로, 색인할 문서를 `./data`(또는 `LOCALMIND_DATA_DIR`)에 두고 `/data` 경로로 폴더를 등록하세요.

### 개별 실행

#### 인프라

```bash
docker compose up -d postgres redis
```

### 로컬 에이전트 (Python 3.11+)

```bash
cd agent
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp ../.env.example .env   # GEMINI_API_KEY 등 설정
python -m app.main        # 127.0.0.1:8000
```

### 백엔드

```bash
cd backend && ./mvnw spring-boot:run   # :8080
```

### 프론트엔드

```bash
cd frontend && pnpm install && pnpm dev  # :3000
```

## 페이지

- `/` — 랜딩, 에이전트 연결 상태 표시
- `/onboarding` — 폴더 등록·해제, 색인 시작/진행률
- `/search` — 대화 목록 + 스트리밍 답변 + 출처 카드(마크다운, [n] 인용↔카드 연결)
- `/documents` — 색인 문서 목록, 원본 열기/삭제
- `/dashboard` — 상태별 문서 수, 색인 실행 이력(agent_runs), 에이전트 상태, 최근 질문
- `/login` — 회원가입/로그인, "로그인 없이 계속" 로컬 모드

## 사용 흐름

1. 웹 접속 → "내 컴퓨터 검색 시작"
2. 로컬 에이전트 연결 확인 (없으면 실행 안내 표시)
3. 검색할 폴더 등록 (읽기 전용, `~/Documents` 등)
4. 파일 탐색 → 텍스트 추출 → 청킹 → 임베딩 → pgvector 저장
5. 자연어 질문 → LangGraph RAG(질의 분석 → 벡터 검색 → cross-encoder 리랭크 → 생성 → 출처 검증)
6. 답변 + 출처(파일, 경로, 페이지) 표시, 후속 질문은 대화 이력으로 참조 해석
7. 로그인 시 대화가 저장되고, 모든 에이전트 호출이 백엔드 프록시(`/api/agent/proxy/**`, JWT)를 경유

## API 요약

- 에이전트: `POST /query`, `POST /query/stream` — `history`로 대화 맥락 전달
  `GET /folders|documents|indexing/status|indexing/runs`, `DELETE /documents/{id}`, `POST /documents/{id}/open`
- 백엔드: `/api/auth/*`, `/api/conversations/*`(생성/메시지/턴 저장/이름변경/삭제), `/api/agent/proxy/**`(에이전트 패스스루)

## 보안/프라이버시 원칙

- 에이전트는 `127.0.0.1`에만 바인딩, 공유 시크릿 Bearer 토큰 필수
- 사용자가 명시적으로 연결한 폴더만 읽기 전용으로 탐색
- 문서 원본과 인덱스는 로컬 DB에 보관, LLM에는 검색된 문맥만 전달
- 변경된 파일만 증분 색인 (sha256 해시 비교)
- watchdog으로 연결 폴더를 상시 감시 — 파일 생성/수정/삭제를 디바운스 후 자동 반영
- 폴더 연결 해제 시 인덱스 보존(revoke) 또는 벡터/문서 삭제(purge) 선택 가능

## RAG 품질 평가

실행 중인 에이전트에 고정 질문셋을 던져 출처 수·rewrite 발생·답변 키워드를 회귀 검증합니다:

```bash
cd agent
cp eval/questions.example.json eval/questions.json   # 코퍼스에 맞게 편집
.venv/bin/python -m app.eval --workspace <워크스페이스-uuid>
```

케이스별 `min_sources`/`max_sources`/`rewritten`/`answer_contains` 기대치를 지정하고, 하나라도 실패하면 종료 코드 1을 반환합니다.

## 데스크톱 앱 (Tauri)

`frontend/src-tauri`에 Tauri 2 셸이 있습니다. Rust 툴체인이 필요합니다:

```bash
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
cd frontend
pnpm tauri dev     # 개발 모드 — 웹뷰가 localhost:3000을 띄움
pnpm tauri build   # 프로덕션 — out/ 정적 번들을 앱에 포함
```

웹뷰 밖의 서비스(에이전트·백엔드·DB)는 별도 실행이 필요합니다(`scripts/dev.sh`). 앱에 함께 묶으려면 에이전트를 PyInstaller 사이드카로, 백엔드를 JRE 번들로 포함하는 후속 작업이 필요합니다.
