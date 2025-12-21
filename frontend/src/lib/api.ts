/**
 * API client for RAG Chatbot backend
 */

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api';

// Types
export interface SourceMetadata {
  document_name: string;
  page_numbers?: number[];
  chunk_id: string;
  relevance_score: number;
  snippet: string;
}

export interface Message {
  id: string;
  conversation_id: string;
  role: 'user' | 'assistant';
  content: string;
  sources?: SourceMetadata[];
  model?: string;
  created_at: string;
}

export interface Conversation {
  id: string;
  title: string | null;
  last_message?: string;
  created_at: string;
  updated_at: string;
}

export interface ConversationDetail {
  id: string;
  title: string | null;
  messages: Message[];
  created_at: string;
  updated_at: string;
}

export interface ChatRequest {
  conversation_id?: string;
  message: string;
  model: 'gpt-5.2' | 'gemini-3-pro-preview';
}

export interface DoneEventData {
  conversation_id: string;
}

export interface StreamEvent {
  type: 'token' | 'sources' | 'done' | 'error';
  data: string | SourceMetadata[] | DoneEventData | null;
}

export interface Document {
  id: string;
  filename: string;
  original_name: string;
  file_type: string;
  file_size: number;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  chunk_count: number;
  error_message?: string;
  created_at: string;
  updated_at: string;
  // Progress fields for processing documents
  progress?: number;
  progress_stage?: string;
  progress_message?: string;
}

export interface RAGASResults {
  faithfulness: number;
  answer_relevancy: number;
  context_precision: number;
  context_recall: number;
  overall_score: number;
}

export interface Evaluation {
  id: string;
  dataset_name: string;
  status: 'running' | 'completed' | 'failed';
  results?: RAGASResults;
  details?: Record<string, unknown>;
  created_at: string;
}

export interface ApiKeyStatus {
  openai: boolean;
  google: boolean;
  cohere: boolean;
  default_model: string;
}

export interface User {
  id: string;
  username: string;
  role: string;
}

// Fetch wrapper with error handling (uses httpOnly cookies for auth)
async function fetchApi<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${API_BASE_URL}${endpoint}`;

  const response = await fetch(url, {
    ...options,
    credentials: 'include', // Include httpOnly cookies for auth
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
    throw new Error(error.detail || `HTTP ${response.status}`);
  }

  // Handle empty responses
  const text = await response.text();
  if (!text) return {} as T;

  return JSON.parse(text);
}

// Chat API with SSE streaming
export async function* chatStream(
  request: ChatRequest
): AsyncGenerator<StreamEvent, void, unknown> {
  const url = `${API_BASE_URL}/chat`;

  const response = await fetch(url, {
    method: 'POST',
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(request),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
    throw new Error(error.detail || `HTTP ${response.status}`);
  }

  const reader = response.body?.getReader();
  if (!reader) {
    throw new Error('No response body');
  }

  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop() || '';

    for (const line of lines) {
      if (line.startsWith('data: ')) {
        try {
          const event: StreamEvent = JSON.parse(line.slice(6));
          yield event;
        } catch (e) {
          console.error('Failed to parse SSE event:', e);
        }
      }
    }
  }
}

// Conversation API
export async function getConversations(): Promise<Conversation[]> {
  return fetchApi<Conversation[]>('/conversations');
}

export async function getConversation(id: string): Promise<ConversationDetail> {
  return fetchApi<ConversationDetail>(`/conversations/${id}`);
}

export async function deleteConversation(id: string): Promise<void> {
  await fetchApi(`/conversations/${id}`, { method: 'DELETE' });
}

export async function updateConversationTitle(id: string, title: string): Promise<Conversation> {
  return fetchApi<Conversation>(`/conversations/${id}`, {
    method: 'PATCH',
    body: JSON.stringify({ title }),
  });
}

// Auth API - uses httpOnly cookies (set by backend)
export async function login(username: string, password: string): Promise<User> {
  // Backend sets httpOnly cookie automatically on successful login
  await fetchApi<{ token: string }>('/admin/auth', {
    method: 'POST',
    body: JSON.stringify({ username, password }),
  });

  // Return user info (cookie is already set by backend)
  return {
    id: username,
    username: username,
    role: 'admin',
  };
}

export async function logout(): Promise<void> {
  // Backend clears httpOnly cookie
  await fetchApi('/admin/auth/logout', { method: 'POST' });
}

export async function checkAuth(): Promise<User> {
  // Use /auth/me endpoint which validates the httpOnly cookie
  return fetchApi<User>('/admin/auth/me');
}

export async function changePassword(currentPassword: string, newPassword: string): Promise<void> {
  await fetchApi('/admin/auth/password', {
    method: 'POST',
    body: JSON.stringify({
      current_password: currentPassword,
      new_password: newPassword,
    }),
  });
}

// Documents API
export async function getDocuments(): Promise<Document[]> {
  const response = await fetchApi<{ documents: Document[]; total: number }>('/admin/documents');
  return response.documents || [];
}

export async function uploadDocument(file: File): Promise<{ id: string }> {
  const formData = new FormData();
  formData.append('file', file);

  // Uses httpOnly cookie for auth (credentials: 'include')
  const response = await fetch(`${API_BASE_URL}/admin/documents`, {
    method: 'POST',
    credentials: 'include',
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Upload failed' }));
    throw new Error(error.detail);
  }

  return response.json();
}

export async function deleteDocument(id: string): Promise<void> {
  await fetchApi(`/admin/documents/${id}`, { method: 'DELETE' });
}

export async function getDocument(id: string): Promise<Document> {
  return fetchApi<Document>(`/admin/documents/${id}`);
}

export async function uploadDocumentUrl(url: string): Promise<{ id: string }> {
  return fetchApi('/admin/documents/url', {
    method: 'POST',
    body: JSON.stringify({ url }),
  });
}

export async function reprocessDocument(id: string): Promise<Document> {
  return fetchApi<Document>(`/admin/documents/${id}/reprocess`, {
    method: 'POST',
  });
}

// Settings API
export async function getApiKeyStatus(): Promise<ApiKeyStatus> {
  return fetchApi<ApiKeyStatus>('/admin/settings/api-keys');
}

export async function updateApiKey(
  provider: 'openai' | 'google' | 'cohere',
  apiKey: string
): Promise<void> {
  await fetchApi('/admin/settings/api-keys', {
    method: 'PUT',
    body: JSON.stringify({ provider, api_key: apiKey }),
  });
}

export async function deleteApiKey(provider: 'openai' | 'google' | 'cohere'): Promise<void> {
  await fetchApi(`/admin/settings/api-keys/${provider}`, {
    method: 'DELETE',
  });
}

export async function testApiKey(
  provider: 'openai' | 'google',
  apiKey: string
): Promise<{ valid: boolean; models?: string[]; error?: string }> {
  return fetchApi('/admin/settings/api-keys/test', {
    method: 'POST',
    body: JSON.stringify({ provider, api_key: apiKey }),
  });
}

export async function updateDefaultModel(model: string): Promise<void> {
  await fetchApi('/admin/settings/default-model', {
    method: 'PUT',
    body: JSON.stringify({ model }),
  });
}

// Evaluations API
export async function getEvaluations(): Promise<Evaluation[]> {
  const response = await fetchApi<{ evaluations: Evaluation[]; total: number }>('/admin/evaluations');
  return response.evaluations || [];
}

export async function getEvaluation(id: string): Promise<Evaluation> {
  return fetchApi<Evaluation>(`/admin/evaluations/${id}`);
}

export async function createEvaluation(file: File): Promise<{ id: string }> {
  const formData = new FormData();
  formData.append('file', file);

  const response = await fetch(`${API_BASE_URL}/admin/evaluations`, {
    method: 'POST',
    credentials: 'include',
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Upload failed' }));
    throw new Error(error.detail);
  }

  return response.json();
}

export async function deleteEvaluation(id: string): Promise<void> {
  await fetchApi(`/admin/evaluations/${id}`, { method: 'DELETE' });
}

// RAG Settings API
export interface RAGSettings {
  chunk_size: number;
  chunk_overlap: number;
  top_k_retrieval: number;
  top_k_rerank: number;
}

export async function getRAGSettings(): Promise<RAGSettings> {
  return fetchApi<RAGSettings>('/admin/settings/rag-settings');
}

export async function updateRAGSettings(settings: RAGSettings): Promise<void> {
  await fetchApi('/admin/settings/rag-settings', {
    method: 'PUT',
    body: JSON.stringify(settings),
  });
}
