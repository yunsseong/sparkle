/**
 * Zustand store for global state management
 */

import { create } from 'zustand';
import type { Conversation, Message, SourceMetadata, User } from './api';

export type ModelType = 'gpt-4o' | 'gemini-2.0-flash' | 'local';

interface ChatState {
  // Current conversation
  currentConversationId: string | null;
  messages: Message[];
  isStreaming: boolean;
  streamingContent: string;
  sources: SourceMetadata[];

  // Conversation list
  conversations: Conversation[];

  // Settings
  selectedModel: ModelType;

  // Actions
  setCurrentConversation: (id: string | null) => void;
  setMessages: (messages: Message[]) => void;
  addMessage: (message: Message) => void;
  setIsStreaming: (streaming: boolean) => void;
  setStreamingContent: (content: string) => void;
  appendStreamingContent: (chunk: string) => void;
  setSources: (sources: SourceMetadata[]) => void;
  setConversations: (conversations: Conversation[]) => void;
  setSelectedModel: (model: ModelType) => void;
  clearChat: () => void;
}

export const useChatStore = create<ChatState>()((set) => ({
  currentConversationId: null,
  messages: [],
  isStreaming: false,
  streamingContent: '',
  sources: [],
  conversations: [],
  selectedModel: 'gpt-4o',

  setCurrentConversation: (id) => set({ currentConversationId: id }),
  setMessages: (messages) => set({ messages }),
  addMessage: (message) => set((state) => ({ messages: [...state.messages, message] })),
  setIsStreaming: (streaming) => set({ isStreaming: streaming }),
  setStreamingContent: (content) => set({ streamingContent: content }),
  appendStreamingContent: (chunk) => set((state) => ({
    streamingContent: state.streamingContent + chunk
  })),
  setSources: (sources) => set({ sources }),
  setConversations: (conversations) => set({ conversations }),
  setSelectedModel: (model) => set({ selectedModel: model }),
  clearChat: () => set({
    currentConversationId: null,
    messages: [],
    streamingContent: '',
    sources: []
  }),
}));

// Admin store - uses HttpOnly cookies for auth, so we just track state
interface AdminState {
  isAuthenticated: boolean;
  user: User | null;
  setIsAuthenticated: (authenticated: boolean) => void;
  setUser: (user: User | null) => void;
  logout: () => void;
}

export const useAdminStore = create<AdminState>()((set) => ({
  isAuthenticated: false,
  user: null,
  setIsAuthenticated: (authenticated) => set({ isAuthenticated: authenticated }),
  setUser: (user) => set({ user }),
  logout: () => set({ isAuthenticated: false, user: null }),
}));

// UI store
export type Theme = 'light' | 'dark';

interface UIState {
  sidebarOpen: boolean;
  theme: Theme;
  toggleSidebar: () => void;
  setSidebarOpen: (open: boolean) => void;
  setTheme: (theme: Theme) => void;
  toggleTheme: () => void;
}

export const useUIStore = create<UIState>()((set) => ({
  sidebarOpen: true,
  theme: 'dark',
  toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
  setSidebarOpen: (open) => set({ sidebarOpen: open }),
  setTheme: (theme) => set({ theme }),
  toggleTheme: () => set((state) => ({ theme: state.theme === 'dark' ? 'light' : 'dark' })),
}));

// Toast store
export type ToastType = 'success' | 'error' | 'warning' | 'info';

export interface Toast {
  id: string;
  type: ToastType;
  title?: string;
  message: string;
  duration: number;
}

interface ToastState {
  toasts: Toast[];
  addToast: (toast: Omit<Toast, 'id'>) => void;
  removeToast: (id: string) => void;
  clearToasts: () => void;
}

export const useToastStore = create<ToastState>()((set) => ({
  toasts: [],
  addToast: (toast) =>
    set((state) => ({
      toasts: [
        ...state.toasts,
        { ...toast, id: `toast-${Date.now()}-${Math.random().toString(36).slice(2, 9)}` },
      ],
    })),
  removeToast: (id) =>
    set((state) => ({
      toasts: state.toasts.filter((t) => t.id !== id),
    })),
  clearToasts: () => set({ toasts: [] }),
}));

// Toast helper function
export const toast = {
  success: (message: string, title?: string) =>
    useToastStore.getState().addToast({ type: 'success', message, title, duration: 3000 }),
  error: (message: string, title?: string) =>
    useToastStore.getState().addToast({ type: 'error', message, title, duration: 5000 }),
  warning: (message: string, title?: string) =>
    useToastStore.getState().addToast({ type: 'warning', message, title, duration: 4000 }),
  info: (message: string, title?: string) =>
    useToastStore.getState().addToast({ type: 'info', message, title, duration: 3000 }),
};
