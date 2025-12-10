# RAG Chatbot

문서 기반 AI 챗봇 시스템 - Hybrid Search (Vector + BM25)와 LLM 스트리밍을 지원합니다.

## 기술 스택

### Backend
- **Framework**: FastAPI (Python 3.11)
- **Database**: PostgreSQL + pgvector
- **Vector Store**: Qdrant
- **Cache/Queue**: Redis + Celery
- **LLM**: OpenAI GPT-4/3.5, Google Gemini Pro

### Frontend
- **Framework**: Next.js 14 (App Router)
- **State**: Zustand
- **Styling**: Tailwind CSS
- **Language**: TypeScript

## 주요 기능

- **Hybrid Search**: Vector 검색 + BM25 전문 검색을 RRF로 결합
- **실시간 스트리밍**: SSE를 통한 LLM 응답 스트리밍
- **다중 LLM 지원**: OpenAI, Google Gemini 모델 선택
- **문서 처리**: PDF, DOCX, PPTX, TXT, MD, URL 지원
- **비동기 처리**: Celery를 통한 문서 임베딩 백그라운드 처리
- **관리자 패널**: 문서 관리, API 키 설정, 시스템 모니터링

## 프로젝트 구조

```
rag-chatbot/
├── backend/
│   ├── api/                 # API 엔드포인트
│   │   ├── admin/          # 관리자 API (인증, 문서, 설정)
│   │   ├── chat.py         # 채팅 스트리밍 API
│   │   └── conversations.py # 대화 CRUD
│   ├── core/
│   │   ├── rag/            # RAG 파이프라인
│   │   │   ├── embeddings.py    # 임베딩 서비스
│   │   │   ├── hybrid_search.py # Vector + BM25 검색
│   │   │   ├── llm_stream.py    # LLM 스트리밍
│   │   │   └── pipeline.py      # RAG 오케스트레이터
│   │   └── document_processor.py
│   ├── db/                  # 데이터베이스 모델
│   ├── integrations/        # 외부 서비스 클라이언트
│   ├── schemas/             # Pydantic 스키마
│   ├── tasks/               # Celery 비동기 작업
│   └── utils/               # 유틸리티 (인증, 암호화)
├── frontend/
│   └── src/
│       ├── app/             # Next.js App Router
│       │   ├── admin/       # 관리자 페이지
│       │   └── page.tsx     # 메인 채팅 페이지
│       ├── components/
│       │   └── chat/        # 채팅 컴포넌트
│       └── lib/             # API 클라이언트, 스토어
├── docker-compose.yml
└── README.md
```

## 시작하기

### 사전 요구사항

- Docker & Docker Compose
- Node.js 18+
- Python 3.11+

### 1. 환경 변수 설정

```bash
# backend/.env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/ragchat
REDIS_URL=redis://localhost:6379/0
QDRANT_URL=http://localhost:6333
SECRET_KEY=your-secret-key-change-in-production
ENCRYPTION_KEY=your-32-byte-encryption-key-here

# frontend/.env.local
NEXT_PUBLIC_API_URL=http://localhost:8000/api
```

### 2. 인프라 시작

```bash
docker-compose up -d
```

이 명령어로 다음 서비스가 시작됩니다:
- PostgreSQL (5432) - pgvector 확장 포함
- Qdrant (6333) - 벡터 데이터베이스
- Redis (6379) - 캐시 및 Celery 브로커
- Backend API (8000) - FastAPI 서버
- Celery Worker - 문서 처리 워커

### 3. 프론트엔드 시작

```bash
cd frontend
npm install
npm run dev
```

### 4. 접속

- **채팅**: http://localhost:3000
- **관리자**: http://localhost:3000/admin
  - 기본 계정: `admin` / `admin123`

## API 엔드포인트

### 채팅
- `POST /api/chat` - SSE 스트리밍 채팅

### 대화
- `GET /api/conversations` - 대화 목록
- `GET /api/conversations/{id}` - 대화 상세
- `DELETE /api/conversations/{id}` - 대화 삭제

### 관리자
- `POST /api/admin/auth/login` - 로그인
- `POST /api/admin/auth/logout` - 로그아웃
- `GET /api/admin/documents` - 문서 목록
- `POST /api/admin/documents` - 문서 업로드
- `DELETE /api/admin/documents/{id}` - 문서 삭제
- `GET /api/admin/settings` - 설정 조회
- `PUT /api/admin/settings` - 설정 업데이트

## 설정

### RAG 파라미터

관리자 패널에서 다음 설정을 변경할 수 있습니다:

| 설정 | 기본값 | 설명 |
|------|--------|------|
| chunk_size | 500 | 문서 청크 크기 (토큰) |
| chunk_overlap | 50 | 청크 간 오버랩 (토큰) |
| top_k_retrieval | 10 | 초기 검색 결과 수 |
| top_k_rerank | 5 | 최종 반환 결과 수 |

### 지원 모델

- **OpenAI**: GPT-4, GPT-4 Turbo, GPT-3.5 Turbo
- **Google**: Gemini Pro

## 개발

### 백엔드 개발 서버

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```

### Celery 워커

```bash
cd backend
celery -A tasks.worker worker --loglevel=info
```

### 프론트엔드 빌드

```bash
cd frontend
npm run build
npm start
```

## 아키텍처

```
┌─────────────────┐     ┌─────────────────┐
│   Next.js 14    │────▶│   FastAPI       │
│   (Frontend)    │ SSE │   (Backend)     │
└─────────────────┘     └────────┬────────┘
                                 │
        ┌────────────────────────┼────────────────────────┐
        ▼                        ▼                        ▼
┌───────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  PostgreSQL   │     │     Qdrant      │     │     Redis       │
│  + pgvector   │     │  (Vector DB)    │     │  (Cache/Queue)  │
└───────────────┘     └─────────────────┘     └────────┬────────┘
                                                       │
                                              ┌────────▼────────┐
                                              │  Celery Worker  │
                                              │  (Doc Process)  │
                                              └─────────────────┘
```

## 라이선스

MIT License
