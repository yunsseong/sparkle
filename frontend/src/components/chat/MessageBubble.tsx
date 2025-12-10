'use client';

import { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import { User, Sparkles, Copy, Check, ChevronDown, ChevronUp } from 'lucide-react';
import { cn } from '@/lib/utils';
import type { SourceMetadata } from '@/lib/api';
import { SourceCard } from './SourceCard';

interface MessageBubbleProps {
  role: 'user' | 'assistant';
  content: string;
  sources?: SourceMetadata[];
  isStreaming?: boolean;
}

export function MessageBubble({ role, content, sources, isStreaming = false }: MessageBubbleProps) {
  const [copied, setCopied] = useState(false);
  const [showSources, setShowSources] = useState(false);

  const handleCopy = async () => {
    await navigator.clipboard.writeText(content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const isUser = role === 'user';

  return (
    <div
      className={cn(
        "group flex items-start gap-4 w-full max-w-4xl mx-auto px-4 py-6",
        "animate-slide-up",
        isUser ? "flex-row-reverse" : ""
      )}
    >
      {/* Avatar */}
      <div
        className={cn(
          "flex-shrink-0 w-10 h-10 rounded-xl flex items-center justify-center",
          "transition-all duration-200",
          "bg-background-tertiary text-foreground-muted"
        )}
      >
        {isUser ? <User className="w-5 h-5" /> : <Sparkles className="w-5 h-5" />}
      </div>

      {/* Content */}
      <div className={cn("flex-1 min-w-0", isUser ? "flex flex-col items-end" : "")}>

        {/* Message content */}
        <div
          className={cn(
            "relative rounded-2xl p-4",
            "border border-border",
            isUser
              ? "bg-accent/10 text-foreground max-w-[85%]"
              : "bg-background-secondary"
          )}
        >
          {isUser ? (
            <p className="whitespace-pre-wrap break-words">{content}</p>
          ) : (
            <div className="prose max-w-none">
              <ReactMarkdown
                components={{
                  code: ({ className, children, ...props }) => {
                    const match = /language-(\w+)/.exec(className || '');
                    const isInline = !match;

                    if (isInline) {
                      return (
                        <code className={className} {...props}>
                          {children}
                        </code>
                      );
                    }

                    return (
                      <div className="relative group/code">
                        <div className="absolute top-2 right-2 opacity-0 group-hover/code:opacity-100 transition-opacity">
                          <button
                            onClick={() => navigator.clipboard.writeText(String(children))}
                            className="p-1.5 rounded-md bg-background-tertiary hover:bg-border transition-colors"
                          >
                            <Copy className="w-3.5 h-3.5" />
                          </button>
                        </div>
                        <code className={className} {...props}>
                          {children}
                        </code>
                      </div>
                    );
                  },
                }}
              >
                {content}
              </ReactMarkdown>

              {/* Streaming indicator */}
              {isStreaming && (
                <span className="inline-flex gap-1 ml-1">
                  <span className="w-1.5 h-1.5 rounded-full bg-accent animate-pulse" style={{ animationDelay: '0ms' }} />
                  <span className="w-1.5 h-1.5 rounded-full bg-accent animate-pulse" style={{ animationDelay: '150ms' }} />
                  <span className="w-1.5 h-1.5 rounded-full bg-accent animate-pulse" style={{ animationDelay: '300ms' }} />
                </span>
              )}
            </div>
          )}

          {/* Copy button for assistant messages */}
          {!isUser && !isStreaming && (
            <button
              onClick={handleCopy}
              className={cn(
                "absolute bottom-2 right-2 p-1.5 rounded-lg",
                "bg-background-tertiary/80",
                "opacity-0 group-hover:opacity-100 transition-all duration-200",
                "hover:bg-background-tertiary hover:text-accent"
              )}
            >
              {copied ? (
                <Check className="w-3.5 h-3.5 text-success" />
              ) : (
                <Copy className="w-3.5 h-3.5" />
              )}
            </button>
          )}
        </div>

        {/* Sources section */}
        {sources && sources.length > 0 && (
          <div className="mt-3 w-full">
            <button
              onClick={() => setShowSources(!showSources)}
              className={cn(
                "flex items-center gap-2 px-3 py-1.5 rounded-lg",
                "text-sm text-foreground-muted",
                "hover:bg-background-tertiary transition-colors"
              )}
            >
              <span className="text-accent font-medium">{sources.length}</span>
              <span>출처 문서</span>
              {showSources ? (
                <ChevronUp className="w-4 h-4" />
              ) : (
                <ChevronDown className="w-4 h-4" />
              )}
            </button>

            {showSources && (
              <div className="mt-2 space-y-2 animate-slide-up">
                {sources.map((source, index) => (
                  <SourceCard key={source.chunk_id || index} source={source} />
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
