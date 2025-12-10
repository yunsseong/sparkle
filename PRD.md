# RAG Chatbot PRD (Product Requirements Document)

## 1. 개요

### 1.1 제품 비전
PDF, DOCX, 웹 URL 등 다양한 문서를 기반으로 한 RAG(Retrieval-Augmented Generation) 챗봇 시스템. 하이브리드 검색과 Re-ranking을 통한 고품질 답변 제공.

### 1.2 핵심 가치
- **정확성**: 하이브리드 서치 + Re-ranking으로 관련성 높은 컨텍스트 제공
- **투명성**: 답변 출처 메타데이터 표시로 신뢰성 확보
- **사용성**: Open WebUI 스타일의 직관적 대화 인터페이스
- **평가 가능성**: RAGAS 프레임워크 기반 품질 평가 시스템

---

## 2. 사용자 및 접근 권한

### 2.1 사용자 유형

| 유형 | 설명 | 접근 범위 |
|------|------|-----------|
| **일반 사용자** | 챗봇 사용자 (인증 불필요) | 메인 페이지, 채팅 기능 |
| **관리자** | 단일 관리자 계정 | 어드민 시스템 전체 |

### 2.2 인증 방식
- **일반 사용자**: 인증 없이 공개 접근
- **관리자**: 환경변수 기반 단일 관리자 인증 (ID/PW)

---

## 3. 기능 요구사항

### 3.1 메인 페이지 (채팅 UI)

#### 3.1.1 대화 인터페이스
```
┌─────────────────────────────────────────────┐
│  [모델 선택 ▼]              [새 대화] [기록]│
├─────────────────────────────────────────────┤
│                                             │
│  🤖 안녕하세요! 문서에 대해 질문해주세요.     │
│                                             │
│  👤 RAG가 무엇인가요?                        │
│                                             │
│  🤖 RAG는 Retrieval-Augmented Generation의  │
│     약자로...                               │
│     ──────────────────────────────          │
│     📄 출처: rag-overview.pdf (p.3-5)       │
│                                             │
├─────────────────────────────────────────────┤
│  [메시지 입력...                    ] [전송]│
└─────────────────────────────────────────────┘
```

#### 3.1.2 기능 상세

| 기능 | 설명 | 우선순위 |
|------|------|----------|
| **스트리밍 응답** | SSE를 통한 실시간 토큰 스트리밍 | P0 |
| **모델 선택** | GPT-5.1, Gemini 3.0 선택 가능 | P0 |
| **대화 기록** | 사이드바에서 이전 대화 목록 확인 | P0 |
| **대화 삭제** | 개별 대화 삭제 기능 | P1 |
| **출처 표시** | 답변 하단에 참조 문서 메타데이터 | P0 |
| **대화 이어하기** | 이전 대화 컨텍스트 유지 | P0 |
| **마크다운 렌더링** | 코드 블록, 테이블 등 지원 | P1 |
| **코드 복사** | 코드 블록 원클릭 복사 | P2 |

#### 3.1.3 출처 메타데이터 표시 형식
```typescript
interface SourceMetadata {
  documentName: string;      // "rag-overview.pdf"
  pageNumbers?: number[];    // [3, 4, 5]
  chunkId: string;          // "chunk_abc123"
  relevanceScore: number;   // 0.92
  snippet: string;          // "RAG는 검색 증강 생성의..."
}
```

### 3.2 어드민 시스템

#### 3.2.1 문서 관리

| 기능 | 설명 | 우선순위 |
|------|------|----------|
| **문서 업로드** | PDF, DOCX, PPTX, TXT, MD, 웹 URL | P0 |
| **문서 목록** | 업로드된 문서 리스트 및 상태 확인 | P0 |
| **문서 삭제** | 문서 및 관련 벡터 데이터 삭제 | P0 |
| **처리 상태** | 파싱 → 청킹 → 임베딩 진행률 표시 | P1 |
| **문서 미리보기** | 업로드된 문서 내용 확인 | P2 |
| **재처리** | 문서 재파싱/재임베딩 기능 | P2 |

#### 3.2.2 지원 문서 형식 (LangChain Document Loaders)

| 형식 | LangChain Loader | 비고 |
|------|------------------|------|
| PDF | PyPDFLoader / UnstructuredPDFLoader | 텍스트 + 이미지 OCR |
| DOCX | Docx2txtLoader / UnstructuredWordDocumentLoader | 서식 유지 |
| PPTX | UnstructuredPowerPointLoader | 슬라이드별 처리 |
| TXT/MD | TextLoader / UnstructuredMarkdownLoader | 마크다운 구조 유지 |
| 웹 URL | WebBaseLoader / PlaywrightURLLoader | 동적 페이지 지원 |

#### 3.2.3 API 키 관리

```
┌─────────────────────────────────────────────┐
│ API 키 설정                                 │
├─────────────────────────────────────────────┤
│ OpenAI API Key                              │
│ [sk-*****************************] [저장]   │
│ ✅ 저장됨 (gpt-5.1 사용 가능)                │
│                                             │
│ Google AI API Key                           │
│ [AIza******************************] [저장] │
│ ✅ 저장됨 (gemini-3.0 사용 가능)             │
│                                             │
│ 기본 모델: [GPT-4.1 ▼]                      │
└─────────────────────────────────────────────┘
```

| 기능 | 설명 | 우선순위 |
|------|------|----------|
| **키 등록** | OpenAI, Google AI API 키 저장 | P0 |
| **연결 테스트** | API 키 유효성 검증 | P0 |
| **암호화 저장** | AES-256 암호화 후 DB 저장 | P0 |
| **기본 모델 설정** | 채팅 기본 모델 지정 | P1 |
| **저장 상태 표시** | API 키 저장 완료 시 "저장됨" 상태 표시 | P1 |

#### 3.2.4 RAGAS 평가 시스템

```
┌─────────────────────────────────────────────┐
│ RAG 품질 평가                               │
├─────────────────────────────────────────────┤
│ 평가 데이터셋: [테스트셋_v1.json ▼] [업로드] │
│                                             │
│ [평가 실행]                                 │
│                                             │
│ ═══════════════════════════════════════════ │
│ 최근 평가 결과 (2024-01-15)                 │
│ ───────────────────────────────────────────│
│ Faithfulness:      0.87 ████████░░          │
│ Answer Relevancy:  0.92 █████████░          │
│ Context Precision: 0.78 ███████░░░          │
│ Context Recall:    0.84 ████████░░          │
│ ───────────────────────────────────────────│
│ 종합 점수:         0.85                     │
│                                             │
│ [상세 리포트 보기] [결과 다운로드]           │
└─────────────────────────────────────────────┘
```

| 메트릭 | 설명 |
|--------|------|
| **Faithfulness** | 답변이 컨텍스트에 얼마나 충실한지 |
| **Answer Relevancy** | 답변이 질문에 얼마나 관련 있는지 |
| **Context Precision** | 검색된 컨텍스트의 정밀도 |
| **Context Recall** | 필요한 컨텍스트를 얼마나 찾았는지 |

---

### 3.3 채팅 엔진 (RAG Pipeline)

#### 3.3.1 아키텍처 다이어그램

```
┌─────────────────────────────────────────────────────────────┐
│                        User Query                           │
└─────────────────────────┬───────────────────────────────────┘
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                    Query Processing                         │
│  - Query Embedding (OpenAI/Gemini)                         │
│  - Query Expansion (Optional)                              │
└─────────────────────────┬───────────────────────────────────┘
                          ▼
┌─────────────────────────────────────────────────────────────┐
│              Hybrid Search (Parallel)                       │
│  ┌─────────────────┐    ┌─────────────────┐                │
│  │  Vector Search  │    │   BM25 Search   │                │
│  │  (pgvector)     │    │  (PostgreSQL)   │                │
│  │  cosine sim     │    │  full-text      │                │
│  └────────┬────────┘    └────────┬────────┘                │
│           └──────────┬───────────┘                          │
│                      ▼                                      │
│           ┌─────────────────┐                              │
│           │  RRF Fusion     │                              │
│           │  k=60           │                              │
│           └─────────────────┘                              │
└─────────────────────────┬───────────────────────────────────┘
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                    Re-ranking                               │
│  - Cohere Rerank API or Cross-encoder                      │
│  - Top-K selection (k=5)                                   │
└─────────────────────────┬───────────────────────────────────┘
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                 Context Assembly                            │
│  - Chunk concatenation                                     │
│  - Token limit management (max 8K context)                 │
│  - Source metadata extraction                              │
└─────────────────────────┬───────────────────────────────────┘
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                    LLM Generation                           │
│  - System prompt with RAG instructions                     │
│  - "모르겠습니다" fallback prompting                        │
│  - Streaming response (SSE)                                │
└─────────────────────────┬───────────────────────────────────┘
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                    Response + Sources                       │
└─────────────────────────────────────────────────────────────┘
```

#### 3.3.2 하이브리드 서치 상세

**Vector Search (Semantic)**
```sql
-- pgvector를 사용한 벡터 검색
SELECT id, content, metadata,
       1 - (embedding <=> query_embedding) as similarity
FROM chunks
ORDER BY embedding <=> query_embedding
LIMIT 20;
```

**BM25 Search (Lexical)**
```sql
-- PostgreSQL Full-Text Search
SELECT id, content, metadata,
       ts_rank(search_vector, plainto_tsquery('korean', query)) as rank
FROM chunks
WHERE search_vector @@ plainto_tsquery('korean', query)
ORDER BY rank DESC
LIMIT 20;
```

**RRF (Reciprocal Rank Fusion)**
```typescript
// k = 60 (standard RRF constant)
function rrf(vectorRank: number, bm25Rank: number, k = 60): number {
  const vectorScore = 1 / (k + vectorRank);
  const bm25Score = 1 / (k + bm25Rank);
  return vectorScore + bm25Score;
}
```

#### 3.3.3 Re-ranking 옵션

| 옵션 | 장점 | 단점 |
|------|------|------|
| **Cohere Rerank** | 고품질, 빠름 | 유료 API |
| **Cross-encoder** | 무료, 정확 | 느림 |
| **BGE Reranker** | 무료, 빠름 | 중간 품질 |

권장: **Cohere Rerank** (품질/속도 밸런스)

#### 3.3.4 "모르겠습니다" 프롬프팅

```typescript
const systemPrompt = `
당신은 제공된 문서를 기반으로 질문에 답변하는 AI 어시스턴트입니다.

중요한 규칙:
1. 반드시 제공된 컨텍스트 내의 정보만 사용하여 답변하세요.
2. 컨텍스트에 관련 정보가 없으면, 다음과 같이 답변하세요:
   "죄송합니다. 제공된 문서에서 해당 내용을 찾을 수 없습니다."
3. 추측이나 외부 지식을 사용하지 마세요.
4. 답변 시 가능한 한 출처 문서를 언급하세요.

컨텍스트:
{context}
`;
```

---

## 4. 기술 스택

### 4.1 전체 아키텍처

```
┌─────────────────────────────────────────────────────────────┐
│                      Cloudflare Pages                       │
│  ┌─────────────────────────────────────────────────────┐   │
│  │                    Next.js 14                        │   │
│  │  - App Router                                       │   │
│  │  - Server Components                                │   │
│  │  - Streaming SSR                                    │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────┬───────────────────────────────┘
                              │ HTTPS
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    Backend Server                           │
│  ┌─────────────────────────────────────────────────────┐   │
│  │                    FastAPI                          │   │
│  │  - REST API + SSE                                   │   │
│  │  - SQLAlchemy                                       │   │
│  │  - Celery (문서 처리)                                │   │
│  │  - LangChain Document Loaders                       │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────┬───────────────────────────────┘
                              │
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│   PostgreSQL    │ │    Qdrant       │ │     Redis       │
│   + pgvector    │ │  (Vector DB)    │ │   (Queue/Cache) │
│                 │ │                 │ │                 │
│ - 대화 기록     │ │ - 벡터 임베딩   │ │ - Job Queue     │
│ - 문서 메타     │ │ - 하이브리드    │ │ - 세션 캐시     │
│ - 사용자 데이터 │ │   서치 지원     │ │                 │
└─────────────────┘ └─────────────────┘ └─────────────────┘
```

### 4.2 벡터 데이터베이스 비교 및 권장

| 옵션 | 장점 | 단점 | 권장도 |
|------|------|------|--------|
| **Qdrant** | 하이브리드 서치 내장, 빠름, 셀프호스팅 가능 | 별도 운영 필요 | ⭐⭐⭐⭐⭐ |
| **pgvector** | PostgreSQL 통합, 운영 단순 | 하이브리드 서치 직접 구현 | ⭐⭐⭐⭐ |
| **Weaviate** | GraphQL API, 모듈식 | 무거움 | ⭐⭐⭐ |
| **Pinecone** | 관리형, 빠름 | 비용, 락인 | ⭐⭐⭐ |
| **Milvus** | 대규모 지원 | 복잡한 설정 | ⭐⭐ |

**권장: Qdrant**
- 하이브리드 서치(Dense + Sparse) 네이티브 지원
- RRF 내장
- Docker로 쉬운 배포
- 무료 셀프호스팅

### 4.3 상세 기술 스택

#### Frontend (Next.js 14)
```json
{
  "dependencies": {
    "next": "14.x",
    "react": "18.x",
    "tailwindcss": "3.x",
    "@tanstack/react-query": "5.x",
    "zustand": "4.x",
    "react-markdown": "9.x",
    "highlight.js": "11.x"
  }
}
```

#### Backend (FastAPI)
```txt
# requirements.txt
fastapi>=0.109.0
uvicorn>=0.27.0
sqlalchemy>=2.0.0
psycopg2-binary>=2.9.0
celery>=5.3.0
redis>=5.0.0
qdrant-client>=1.7.0
openai>=1.0.0
google-generativeai>=0.3.0
cohere>=4.0.0

# LangChain Document Loaders
langchain>=0.1.0
langchain-community>=0.0.10
pypdf>=3.17.0
python-docx>=1.1.0
python-pptx>=0.6.23
unstructured>=0.12.0
beautifulsoup4>=4.12.0
playwright>=1.40.0
```

### 4.4 인프라

| 구성요소 | 서비스/도구 | 비고 |
|----------|------------|------|
| Frontend 호스팅 | Cloudflare Pages | 자동 배포 |
| Backend 호스팅 | Railway / Render / VPS | FastAPI 서버 |
| PostgreSQL | Supabase / Railway | 관리형 추천 |
| Qdrant | Qdrant Cloud / Self-hosted | Docker 배포 |
| Redis | Upstash / Railway | Bull Queue용 |
| CI/CD | GitHub Actions | 자동화 파이프라인 |

---

## 5. 데이터 모델

### 5.1 PostgreSQL Schema

```sql
-- 대화 세션
CREATE TABLE conversations (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  title VARCHAR(255),
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);

-- 메시지
CREATE TABLE messages (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
  role VARCHAR(20) NOT NULL, -- 'user' | 'assistant'
  content TEXT NOT NULL,
  sources JSONB, -- 출처 메타데이터
  model VARCHAR(50), -- 'gpt-5.1' | 'gemini-3.0'
  created_at TIMESTAMP DEFAULT NOW()
);

-- 문서
CREATE TABLE documents (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  filename VARCHAR(255) NOT NULL,
  original_name VARCHAR(255) NOT NULL,
  file_type VARCHAR(50) NOT NULL,
  file_size INTEGER NOT NULL,
  status VARCHAR(20) DEFAULT 'pending', -- 'pending' | 'processing' | 'completed' | 'failed'
  chunk_count INTEGER DEFAULT 0,
  error_message TEXT,
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);

-- 청크 (BM25용)
CREATE TABLE chunks (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
  content TEXT NOT NULL,
  metadata JSONB, -- page_number, section, etc.
  search_vector TSVECTOR,
  created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_chunks_search ON chunks USING GIN(search_vector);

-- 설정
CREATE TABLE settings (
  key VARCHAR(100) PRIMARY KEY,
  value TEXT NOT NULL, -- 암호화된 값
  updated_at TIMESTAMP DEFAULT NOW()
);

-- RAGAS 평가 결과
CREATE TABLE evaluations (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  dataset_name VARCHAR(255),
  faithfulness DECIMAL(4,3),
  answer_relevancy DECIMAL(4,3),
  context_precision DECIMAL(4,3),
  context_recall DECIMAL(4,3),
  overall_score DECIMAL(4,3),
  details JSONB,
  created_at TIMESTAMP DEFAULT NOW()
);
```

### 5.2 Qdrant Collection Schema

```typescript
// Qdrant Collection 설정
const collectionConfig = {
  vectors: {
    size: 1536, // OpenAI embedding dimension
    distance: 'Cosine'
  },
  sparse_vectors: {
    text: {} // BM25용 sparse vector
  }
};

// Point 구조
interface QdrantPoint {
  id: string; // chunk UUID
  vector: number[]; // dense embedding
  sparse_vectors: {
    text: {
      indices: number[];
      values: number[];
    }
  };
  payload: {
    document_id: string;
    content: string;
    page_number?: number;
    section?: string;
    filename: string;
  };
}
```

---

## 6. API 명세

### 6.1 채팅 API

```typescript
// POST /api/chat
interface ChatRequest {
  conversationId?: string; // 없으면 새 대화 생성
  message: string;
  model: 'gpt-5.1' | 'gemini-3.0';
}

// SSE Response
interface ChatStreamEvent {
  type: 'token' | 'sources' | 'done' | 'error';
  data: string | SourceMetadata[] | null;
}

// GET /api/conversations
interface ConversationListResponse {
  conversations: {
    id: string;
    title: string;
    lastMessage: string;
    updatedAt: string;
  }[];
}

// GET /api/conversations/:id
interface ConversationDetailResponse {
  id: string;
  messages: Message[];
}

// DELETE /api/conversations/:id
// 204 No Content
```

### 6.2 어드민 API

```typescript
// POST /api/admin/auth
interface AdminAuthRequest {
  username: string;
  password: string;
}
interface AdminAuthResponse {
  token: string;
}

// POST /api/admin/documents
// multipart/form-data
// file: File
interface DocumentUploadResponse {
  id: string;
  status: 'pending';
}

// GET /api/admin/documents
interface DocumentListResponse {
  documents: Document[];
}

// DELETE /api/admin/documents/:id
// 204 No Content

// PUT /api/admin/settings/api-keys
interface ApiKeyUpdateRequest {
  provider: 'openai' | 'google';
  apiKey: string;
}

// POST /api/admin/settings/api-keys/test
interface ApiKeyTestRequest {
  provider: 'openai' | 'google';
  apiKey: string;
}
interface ApiKeyTestResponse {
  valid: boolean;
  models?: string[];
  error?: string;
}

// POST /api/admin/evaluations
// multipart/form-data
// dataset: File (JSON)
interface EvaluationResponse {
  id: string;
  status: 'running';
}

// GET /api/admin/evaluations/:id
interface EvaluationDetailResponse {
  id: string;
  status: 'running' | 'completed' | 'failed';
  results?: RAGASResults;
}
```

---

## 7. 비기능 요구사항

### 7.1 성능

| 메트릭 | 목표 |
|--------|------|
| 채팅 첫 토큰 응답 | < 2초 |
| 검색 레이턴시 | < 500ms |
| 문서 처리 속도 | 10페이지/초 |
| 동시 사용자 | 100명 |

### 7.2 보안

- API 키 AES-256 암호화 저장
- 관리자 인증 JWT + HttpOnly Cookie
- CORS 설정 (허용 도메인 제한)
- Rate Limiting (100 req/min per IP)
- SQL Injection 방지 (Parameterized Query)

### 7.3 가용성

- 99.5% Uptime 목표
- 자동 재시작 (PM2 / Docker)
- Health Check 엔드포인트
- 에러 로깅 및 알림

---

## 8. UI/UX 가이드라인

### 8.1 디자인 원칙
- **미니멀**: Open WebUI 스타일의 깔끔한 인터페이스
- **다크/라이트 모드**: 시스템 설정 연동
- **반응형**: 모바일 ~ 데스크톱 지원
- **접근성**: WCAG 2.1 AA 준수

### 8.2 컬러 시스템

```css
/* Light Mode */
--background: #ffffff;
--foreground: #0a0a0a;
--primary: #2563eb;
--secondary: #64748b;
--accent: #f59e0b;

/* Dark Mode */
--background: #0a0a0a;
--foreground: #fafafa;
--primary: #3b82f6;
--secondary: #94a3b8;
--accent: #fbbf24;
```

### 8.3 주요 컴포넌트

- **ChatInput**: 자동 높이 조절 텍스트 영역
- **MessageBubble**: 마크다운 렌더링 + 코드 하이라이팅
- **SourceCard**: 접이식 출처 정보 카드
- **ModelSelector**: 드롭다운 모델 선택
- **ConversationList**: 사이드바 대화 목록

---

## 9. 개발 마일스톤

### Phase 1: 기반 구축 (Week 1-2)
- [ ] 프로젝트 초기 설정 (FastAPI, Next.js)
- [ ] PostgreSQL + Qdrant 설정
- [ ] 기본 인증 시스템 (관리자)
- [ ] CI/CD 파이프라인 구축

### Phase 2: 핵심 RAG (Week 3-4)
- [ ] 문서 파싱 파이프라인 (LangChain Document Loaders 활용)
- [ ] 청킹 및 임베딩
- [ ] 하이브리드 서치 구현 (BM25 + Vector)
- [ ] RRF 적용
- [ ] Re-ranking 통합

### Phase 3: 채팅 UI (Week 5-6)
- [ ] 채팅 인터페이스 개발
- [ ] 스트리밍 응답 구현
- [ ] 대화 기록 관리
- [ ] 출처 표시 기능

### Phase 4: 어드민 (Week 7-8)
- [ ] 문서 관리 UI
- [ ] API 키 관리
- [ ] RAGAS 평가 시스템

### Phase 5: 최적화 & 배포 (Week 9-10)
- [ ] 성능 최적화
- [ ] 에러 핸들링 강화
- [ ] 프로덕션 배포
- [ ] 모니터링 설정

---

## 10. 부록

### 10.1 환경변수

```env
# Database
DATABASE_URL=postgresql://user:pass@host:5432/db

# Qdrant
QDRANT_URL=http://localhost:6333
QDRANT_API_KEY=

# Redis
REDIS_URL=redis://localhost:6379

# Encryption
ENCRYPTION_KEY=32-byte-secret-key

# Admin
ADMIN_USERNAME=admin
ADMIN_PASSWORD_HASH=bcrypt-hashed-password
JWT_SECRET=jwt-secret-key

# External APIs (관리자가 설정)
# OPENAI_API_KEY (DB에 암호화 저장)
# GOOGLE_AI_API_KEY (DB에 암호화 저장)

# Reranking
COHERE_API_KEY=
```

### 10.2 참고 자료
- [LangChain RAG Documentation](https://python.langchain.com/docs/use_cases/question_answering/)
- [Qdrant Hybrid Search](https://qdrant.tech/documentation/concepts/hybrid-queries/)
- [RAGAS Framework](https://docs.ragas.io/)
- [Open WebUI](https://github.com/open-webui/open-webui)
