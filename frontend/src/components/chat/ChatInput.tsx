'use client';

import { useState, useRef, useEffect, KeyboardEvent } from 'react';
import { Send, Loader2 } from 'lucide-react';
import { cn } from '@/lib/utils';

interface ChatInputProps {
  onSend: (message: string) => void;
  isLoading?: boolean;
  placeholder?: string;
}

export function ChatInput({ onSend, isLoading = false, placeholder = '메시지를 입력하세요...' }: ChatInputProps) {
  const [message, setMessage] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Auto-resize textarea
  useEffect(() => {
    const textarea = textareaRef.current;
    if (textarea) {
      textarea.style.height = 'auto';
      textarea.style.height = `${Math.min(textarea.scrollHeight, 200)}px`;
    }
  }, [message]);

  const handleSubmit = () => {
    if (message.trim() && !isLoading) {
      onSend(message.trim());
      setMessage('');
      if (textareaRef.current) {
        textareaRef.current.style.height = 'auto';
      }
    }
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  return (
    <div className="relative w-full max-w-4xl mx-auto px-3 md:px-4">
      <div
        className={cn(
          "relative flex items-end gap-3 rounded-2xl",
          "bg-background-secondary",
          "border border-border",
          "transition-all duration-200",
          "focus-within:border-accent/50 focus-within:shadow-glow"
        )}
      >
        <textarea
          ref={textareaRef}
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={placeholder}
          disabled={isLoading}
          rows={1}
          aria-label="메시지 입력"
          className={cn(
            "flex-1 resize-none bg-transparent",
            "py-4 pl-5 pr-2",
            "text-foreground placeholder:text-foreground-subtle",
            "focus:outline-none",
            "min-h-[56px] max-h-[200px]",
            "disabled:opacity-50"
          )}
        />

        <button
          onClick={handleSubmit}
          disabled={!message.trim() || isLoading}
          aria-label={isLoading ? '전송 중' : '메시지 전송'}
          className={cn(
            "flex-shrink-0 w-10 h-10 flex items-center justify-center rounded-xl mr-2 mb-2",
            "transition-all duration-200",
            "disabled:opacity-30 disabled:cursor-not-allowed",
            message.trim() && !isLoading
              ? "bg-accent text-background hover:bg-accent-hover hover:scale-105 active:scale-95"
              : "bg-border text-foreground-subtle"
          )}
        >
          {isLoading ? (
            <Loader2 className="w-5 h-5 animate-spin" aria-hidden="true" />
          ) : (
            <Send className="w-5 h-5" aria-hidden="true" />
          )}
        </button>
      </div>
    </div>
  );
}
