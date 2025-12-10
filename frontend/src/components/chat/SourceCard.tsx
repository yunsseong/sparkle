'use client';

import { FileText } from 'lucide-react';
import { cn } from '@/lib/utils';
import type { SourceMetadata } from '@/lib/api';

interface SourceCardProps {
  source: SourceMetadata;
}

export function SourceCard({ source }: SourceCardProps) {
  const relevancePercent = Math.round(source.relevance_score * 100);

  return (
    <div
      className={cn(
        "group relative p-4 rounded-xl",
        "bg-background-tertiary",
        "border border-border",
        "hover:bg-background-secondary hover:border-border-hover transition-all duration-200"
      )}
    >
      <div className="flex items-start gap-3">
        {/* Icon */}
        <div className="flex-shrink-0 w-9 h-9 rounded-lg bg-accent/10 flex items-center justify-center">
          <FileText className="w-4 h-4 text-accent" />
        </div>

        {/* Content */}
        <div className="flex-1 min-w-0">
          {/* Document name and page */}
          <div className="flex items-center gap-2 mb-1">
            <h4 className="text-sm font-medium text-foreground truncate">
              {source.document_name}
            </h4>
            {source.page_numbers && source.page_numbers.length > 0 && (
              <span className="flex-shrink-0 text-xs text-foreground-subtle px-2 py-0.5 rounded-full bg-background-secondary">
                p.{source.page_numbers.join(', ')}
              </span>
            )}
          </div>

          {/* Snippet */}
          <p className="text-sm text-foreground-muted line-clamp-2">
            {source.snippet}
          </p>
        </div>

        {/* Relevance score */}
        <div className="flex-shrink-0 text-right">
          <div
            className={cn(
              "text-sm font-medium",
              relevancePercent >= 80 ? "text-success" :
              relevancePercent >= 60 ? "text-accent" :
              "text-foreground-muted"
            )}
          >
            {relevancePercent}%
          </div>
          <div className="text-[10px] text-foreground-subtle mt-0.5">
            관련도
          </div>
        </div>
      </div>

      {/* Hover effect line */}
      <div className="absolute bottom-0 left-4 right-4 h-0.5 bg-gradient-to-r from-transparent via-accent/50 to-transparent opacity-0 group-hover:opacity-100 transition-opacity" />
    </div>
  );
}
