'use client';

import { useEffect } from 'react';
import { Plus, MessageSquare, Settings, PanelLeftClose, PanelLeft, Sparkles, Trash2 } from 'lucide-react';
import { ThemeToggle } from '@/components/ThemeToggle';
import { cn, formatDate, truncate } from '@/lib/utils';
import { useChatStore, useUIStore, toast } from '@/lib/store';
import { getConversations, getConversation, deleteConversation } from '@/lib/api';
import { logger } from '@/lib/logger';
import Link from 'next/link';

export function Sidebar() {
  const { sidebarOpen, toggleSidebar } = useUIStore();
  const {
    conversations,
    setConversations,
    currentConversationId,
    setCurrentConversation,
    setMessages,
    clearChat
  } = useChatStore();

  // Fetch conversations on mount
  useEffect(() => {
    const fetchConversations = async () => {
      try {
        const data = await getConversations();
        setConversations(data);
      } catch (error) {
        logger.error('Failed to fetch conversations', 'Sidebar', error);
      }
    };

    fetchConversations();
  }, [setConversations]);

  const handleSelectConversation = async (id: string) => {
    try {
      const conversation = await getConversation(id);
      setCurrentConversation(id);
      setMessages(conversation.messages);
      // 모바일에서 대화 선택 시 사이드바 닫기
      if (window.innerWidth < 768) {
        toggleSidebar();
      }
    } catch (error) {
      logger.error('Failed to load conversation', 'Sidebar', error);
      toast.error('대화를 불러오는데 실패했습니다.');
    }
  };

  const handleNewChat = () => {
    clearChat();
  };

  const handleDeleteConversation = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    try {
      await deleteConversation(id);
      setConversations(conversations.filter(c => c.id !== id));
      if (currentConversationId === id) {
        clearChat();
      }
    } catch (error) {
      logger.error('Failed to delete conversation', 'Sidebar', error);
      toast.error('대화 삭제에 실패했습니다.');
    }
  };

  return (
    <>
      {/* Mobile Backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/50 z-30 md:hidden"
          onClick={toggleSidebar}
          aria-hidden="true"
        />
      )}

      {/* Sidebar */}
      <aside
        role="navigation"
        aria-label="대화 목록"
        className={cn(
          "fixed left-0 top-0 bottom-0 z-40",
          "w-[280px] md:w-72 bg-background-secondary border-r border-border",
          "flex flex-col",
          "transition-transform duration-300 ease-out",
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        )}
      >
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-transparent">
          <Sparkles className="w-6 h-6 text-accent" aria-hidden="true" />
          <div className="flex items-center gap-1">
            <button
              onClick={handleNewChat}
              aria-label="새 대화"
              className="p-2 rounded-lg hover:bg-background-tertiary transition-colors"
            >
              <Plus className="w-5 h-5 text-foreground-muted" aria-hidden="true" />
            </button>
            <ThemeToggle />
            <Link
              href="/admin"
              aria-label="관리자 설정"
              className="p-2 rounded-lg hover:bg-background-tertiary transition-colors"
            >
              <Settings className="w-5 h-5 text-foreground-muted" aria-hidden="true" />
            </Link>
            <button
              onClick={toggleSidebar}
              aria-label="사이드바 닫기"
              className="p-2 rounded-lg hover:bg-background-tertiary transition-colors"
            >
              <PanelLeftClose className="w-5 h-5 text-foreground-muted" aria-hidden="true" />
            </button>
          </div>
        </div>

        {/* Conversation List */}
        <div className="flex-1 overflow-y-auto p-3 space-y-1">
          {conversations.length === 0 ? (
            <div className="text-center text-foreground-subtle text-sm py-8">
              대화 기록이 없습니다
            </div>
          ) : (
            conversations.map((conversation) => (
              <div
                key={conversation.id}
                onClick={() => handleSelectConversation(conversation.id)}
                className={cn(
                  "group relative w-full p-3 rounded-xl cursor-pointer",
                  "text-left transition-all duration-200",
                  currentConversationId === conversation.id
                    ? "bg-accent/10"
                    : "hover:bg-background-tertiary"
                )}
              >
                <p className={cn(
                  "text-sm font-medium truncate pr-6",
                  currentConversationId === conversation.id
                    ? "text-accent"
                    : "text-foreground"
                )}>
                  {truncate(conversation.title || '새 대화', 50)}
                </p>
                <p className="text-xs text-foreground-subtle mt-0.5">
                  {formatDate(conversation.updated_at)}
                </p>
                <button
                  onClick={(e) => handleDeleteConversation(e, conversation.id)}
                  className={cn(
                    "absolute right-2 top-1/2 -translate-y-1/2",
                    "p-1.5 rounded-lg",
                    "opacity-0 group-hover:opacity-100",
                    "hover:bg-red-500/10 transition-all duration-200"
                  )}
                  aria-label="대화 삭제"
                >
                  <Trash2 className="w-4 h-4 text-red-500" />
                </button>
              </div>
            ))
          )}
        </div>

      </aside>

      {/* Toggle button when sidebar is closed */}
      {!sidebarOpen && (
        <button
          onClick={toggleSidebar}
          aria-label="사이드바 열기"
          className={cn(
            "fixed left-4 top-4 z-50",
            "p-2 rounded-lg",
            "bg-background-secondary",
            "border border-border",
            "hover:bg-background-tertiary hover:border-border-hover transition-all duration-200"
          )}
        >
          <PanelLeft className="w-5 h-5 text-foreground-muted" aria-hidden="true" />
        </button>
      )}
    </>
  );
}
