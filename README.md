# Sparkle

문서 기반 AI 챗봇 시스템 - Hybrid Search (Vector + BM25)와 LLM 스트리밍을 지원합니다.

## 기술 스택

| Layer | Technology |
|-------|------------|
| **Frontend** | Next.js 16 (Turbopack), React 19, TypeScript, Tailwind CSS, Zustand |
| **Backend** | FastAPI (Python 3.11), Celery |
| **Database** | PostgreSQL + pgvector, Qdrant (Vector DB), Redis |
| **LLM** | OpenAI GPT-5.1, Google Gemini 3 Pro |

## 주요 기능

- **Hybrid Search** - Vector 검색 + BM25 전문 검색을 RRF로 결합
- **실시간 스트리밍** - SSE를 통한 LLM 응답 스트리밍
- **다중 LLM 지원** - OpenAI, Google Gemini 모델 선택
- **문서 처리** - PDF, DOCX, PPTX, TXT, MD, URL 지원
- **비동기 처리** - Celery를 통한 문서 임베딩 백그라운드 처리
- **관리자 패널** - 문서 관리, API 키 설정, RAG 파라미터, 비밀번호 변경
- **반응형 디자인** - 모바일/태블릿/데스크톱 지원

## 빠른 시작

```bash
# 1. 환경 변수 설정
cp backend/.env.example backend/.env

# 2. 백엔드 + DB 시작
docker compose up -d --build

# 3. 프론트엔드 시작
cd frontend && npm install && npm run dev
```

### 접속

| URL | 설명 |
|-----|------|
| http://localhost:3000 | 채팅 |
| http://localhost:3000/admin | 관리자 패널 |
| http://localhost:8000/docs | API 문서 (Swagger) |

> 기본 관리자 계정: `admin` / `admin123`

## 프로젝트 구조

```
rag-chatbot/
├── backend/
│   ├── api/                  # API 엔드포인트
│   │   ├── admin/           # 관리자 API (인증, 문서, 설정)
│   │   ├── chat.py          # 채팅 스트리밍 API
│   │   └── conversations.py # 대화 CRUD
│   ├── core/rag/            # RAG 파이프라인
│   │   ├── embeddings.py    # 임베딩 서비스
│   │   ├── hybrid_search.py # Vector + BM25 검색
│   │   ├── llm_stream.py    # LLM 스트리밍
│   │   └── pipeline.py      # RAG 오케스트레이터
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
│       ├── components/chat/ # 채팅 컴포넌트
│       └── lib/             # API 클라이언트, 스토어
└── docker-compose.yml
```

## 설정

### RAG 파라미터

관리자 패널 > 설정에서 변경 가능:

| 설정 | 기본값 | 범위 | 설명 |
|------|--------|------|------|
| chunk_size | 800 | 100-4000 | 문서 청크 크기 (문자) |
| chunk_overlap | 150 | 0-1000 | 청크 간 오버랩 (문자) |
| top_k_retrieval | 30 | 5-100 | 하이브리드 검색 후보 수 |
| top_k_rerank | 8 | 1-20 | LLM에 전달할 최종 컨텍스트 수 |

### 지원 모델

- **OpenAI**: GPT-5.1
- **Google**: Gemini 3 Pro


## 아키텍처

```
┌─────────────────────────────────────────────────────────────┐
│                        Client                                │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              Next.js 16 + React 19                   │   │
│  │         (Turbopack, Tailwind, Zustand)              │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────┬───────────────────────────────────┘
                          │ SSE / REST
┌─────────────────────────▼───────────────────────────────────┐
│                     FastAPI Backend                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │   Chat   │  │  Admin   │  │   RAG    │  │  Tasks   │   │
│  │   API    │  │   API    │  │ Pipeline │  │ (Celery) │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
└───────┬─────────────┬─────────────┬─────────────┬───────────┘
        │             │             │             │
   ┌────▼────┐   ┌────▼────┐   ┌────▼────┐   ┌────▼────┐
   │PostgreSQL│   │  Qdrant │   │  Redis  │   │  LLM    │
   │+pgvector│   │(Vectors)│   │ (Cache) │   │(OpenAI) │
   └─────────┘   └─────────┘   └─────────┘   └─────────┘
```

## 라이선스

MIT License
