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

### 인프라

```bash
docker compose up -d postgres redis
```

### 로컬 에이전트 (Python 3.11+)

```bash
cd agent
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp ../.env.example .env   # DATABASE_URL, OPENAI_API_KEY 등 설정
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

## 사용 흐름

1. 웹 접속 → "내 컴퓨터 검색 시작"
2. 로컬 에이전트 연결 확인 (없으면 실행 안내 표시)
3. 검색할 폴더 등록 (읽기 전용, `~/Documents` 등)
4. 파일 탐색 → 텍스트 추출 → 청킹 → 임베딩 → pgvector 저장
5. 자연어 질문 → LangGraph RAG(질의 분석 → 벡터 검색 → 리랭크 → 생성 → 출처 검증)
6. 답변 + 출처(파일, 경로, 페이지) 표시

## 보안/프라이버시 원칙

- 에이전트는 `127.0.0.1`에만 바인딩, 공유 시크릿 Bearer 토큰 필수
- 사용자가 명시적으로 연결한 폴더만 읽기 전용으로 탐색
- 문서 원본과 인덱스는 로컬 DB에 보관, LLM에는 검색된 문맥만 전달
- 변경된 파일만 증분 색인 (sha256 해시 비교)
- watchdog으로 연결 폴더를 상시 감시 — 파일 생성/수정/삭제를 디바운스 후 자동 반영
- 폴더 연결 해제 시 인덱스 보존(revoke) 또는 벡터/문서 삭제(purge) 선택 가능
