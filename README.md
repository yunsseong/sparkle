# Sparkle

RAG(Retrieval-Augmented Generation) 기반 문서 검색 시스템입니다.
업로드된 문서를 벡터화하여 질문과 관련된 문맥을 자동으로 검색하고, 이를 바탕으로 LLM이 정확한 답변을 생성합니다.
Hybrid Search (Vector + BM25)와 실시간 스트리밍을 지원합니다.
![preview](https://github.com/user-attachments/assets/b62f35bb-7fd6-4a7a-948c-b8372ec9a057)


## 기술 스택

| Layer | Technology |
|-------|------------|
| **Frontend** | Next.js 16 (Turbopack), React 19, TypeScript, Tailwind CSS, Zustand |
| **Backend** | FastAPI (Python 3.11), Celery |
| **Database** | PostgreSQL + pgvector, Qdrant (Vector DB), Redis |
| **LLM** | OpenAI GPT-5.2, Google Gemini 3 Pro |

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

## 사용 방법

### 1. API 키 설정

1. 관리자 패널 접속 (`/admin`)
2. **설정** 메뉴 선택
3. OpenAI 또는 Google API 키 입력 후 저장

### 2. 문서 업로드

1. 관리자 패널 > **문서 관리** 메뉴
2. 파일 드래그 앤 드롭 또는 클릭하여 업로드
3. 지원 형식: PDF, DOCX, PPTX, TXT, MD
4. 업로드 후 자동으로 청킹 및 벡터 임베딩 처리

### 3. 채팅 시작

1. 메인 페이지 (`/`) 접속
2. 질문 입력 후 전송
3. 업로드된 문서 기반으로 AI가 답변 생성
4. 답변에 출처 문서가 함께 표시됨

### 4. RAG 파라미터 튜닝

관리자 패널 > 설정에서 검색 품질 조정:

- **chunk_size**: 문서를 나누는 크기 (작을수록 정밀, 클수록 문맥 유지)
- **top_k_retrieval**: 검색할 후보 문서 수
- **top_k_rerank**: 최종 LLM에 전달할 문서 수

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

- **OpenAI**: GPT-5.2
- **Google**: Gemini 3 Pro


## 아키텍처

```mermaid
flowchart TB
    subgraph Client["🖥️ Client"]
        FE["Next.js 16 + React 19<br/>Turbopack, Tailwind, Zustand"]
    end

    subgraph Backend["⚙️ FastAPI Backend"]
        Chat["Chat API"]
        Admin["Admin API"]
        RAG["RAG Pipeline"]
        Tasks["Tasks (Celery)"]
    end

    subgraph Storage["💾 Storage"]
        PG["PostgreSQL<br/>+ pgvector"]
        QD["Qdrant<br/>Vectors"]
        RD["Redis<br/>Cache"]
    end

    subgraph External["🌐 External"]
        LLM["LLM<br/>OpenAI / Gemini"]
    end

    FE -->|"SSE / REST"| Chat
    FE -->|"REST"| Admin
    Chat --> RAG
    Admin --> PG
    RAG --> QD
    RAG --> PG
    RAG --> LLM
    Tasks --> RD
    Tasks --> QD
```

## 라이선스

MIT License
