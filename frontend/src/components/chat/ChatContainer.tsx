'use client';

import { useRef, useEffect } from 'react';
import { Sparkles } from 'lucide-react';
import { cn } from '@/lib/utils';
import { useChatStore, useUIStore, toast } from '@/lib/store';
import { chatStream, getConversations, type Message as ApiMessage, type SourceMetadata, type DoneEventData } from '@/lib/api';
import { logger } from '@/lib/logger';
import { ChatInput } from './ChatInput';
import { MessageBubble } from './MessageBubble';
import { ModelSelector } from './ModelSelector';

export function ChatContainer() {
  const { sidebarOpen } = useUIStore();
  const {
    messages,
    addMessage,
    isStreaming,
    setIsStreaming,
    streamingContent,
    setStreamingContent,
    appendStreamingContent,
    sources,
    setSources,
    currentConversationId,
    setCurrentConversation,
    setConversations,
    selectedModel,
  } = useChatStore();

  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, streamingContent]);

  const handleSendMessage = async (content: string) => {
    // Add user message
    const userMessage: ApiMessage = {
      id: Date.now().toString(),
      conversation_id: currentConversationId || '',
      role: 'user',
      content,
      created_at: new Date().toISOString(),
    };
    addMessage(userMessage);

    // Start streaming
    setIsStreaming(true);
    setStreamingContent('');
    setSources([]);

    try {
      let fullContent = '';
      let receivedSources: SourceMetadata[] = [];
      const newConversationId = currentConversationId;

      for await (const event of chatStream({
        conversation_id: currentConversationId || undefined,
        message: content,
        model: selectedModel,
      })) {
        switch (event.type) {
          case 'token':
            fullContent += event.data as string;
            appendStreamingContent(event.data as string);
            break;
          case 'sources':
            receivedSources = event.data as SourceMetadata[];
            setSources(receivedSources);
            break;
          case 'done':
            // Get conversation_id from done event
            const doneData = event.data as DoneEventData;
            const conversationId = doneData?.conversation_id;

            // Update current conversation if this is a new conversation
            if (conversationId && !currentConversationId) {
              setCurrentConversation(conversationId);
              // Refresh conversation list to show new conversation in sidebar
              getConversations().then(setConversations).catch((err) => {
                logger.error('Failed to refresh conversations', 'Chat', err);
              });
            }

            // Add assistant message
            const assistantMessage: ApiMessage = {
              id: Date.now().toString(),
              conversation_id: conversationId || currentConversationId || '',
              role: 'assistant',
              content: fullContent,
              sources: receivedSources,
              model: selectedModel,
              created_at: new Date().toISOString(),
            };
            addMessage(assistantMessage);
            setStreamingContent('');
            break;
          case 'error':
            logger.error('Stream error', 'Chat', event.data);
            toast.error('응답 중 오류가 발생했습니다.');
            break;
        }
      }
    } catch (error) {
      logger.error('Chat error', 'Chat', error);
      toast.error('메시지 전송에 실패했습니다.');
    } finally {
      setIsStreaming(false);
    }
  };

  const isEmpty = messages.length === 0 && !streamingContent;

  return (
    <div
      className={cn(
        "relative flex flex-col h-screen transition-all duration-300 bg-background-main",
        sidebarOpen ? "ml-72" : "ml-0"
      )}
    >
      {/* Floating controls */}
      <div className="absolute top-4 right-4 z-10 flex items-center gap-2">
        <ModelSelector />
      </div>

      {/* Messages area */}
      <div className="flex-1 overflow-y-auto">
        {isEmpty ? (
          <div className="h-full flex flex-col items-center justify-center p-8">
            <div className="mb-8">
              <Sparkles className="w-12 h-12 text-accent" />
            </div>
            <h2 className="text-2xl font-serif font-semibold text-foreground mb-3">
              무엇을 도와드릴까요?
            </h2>
            <p className="text-foreground-muted text-center max-w-md">
              업로드된 문서를 기반으로 질문에 답변해 드립니다.
              <br />
              관련 출처와 함께 정확한 정보를 제공합니다.
            </p>
          </div>
        ) : (
          <div className="py-4">
            {messages.map((message, index) => (
              <MessageBubble
                key={message.id || index}
                role={message.role}
                content={message.content}
                sources={message.sources}
              />
            ))}
            {isStreaming && streamingContent && (
              <MessageBubble
                role="assistant"
                content={streamingContent}
                sources={sources}
                isStreaming={true}
              />
            )}
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Input area */}
      <div className="py-4">
        <ChatInput onSend={handleSendMessage} isLoading={isStreaming} />
      </div>
    </div>
  );
}
