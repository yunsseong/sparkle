'use client';

import { useState, useRef, useEffect } from 'react';
import { ChevronDown, Check, Sparkles } from 'lucide-react';
import { cn } from '@/lib/utils';
import { useChatStore, type ModelType } from '@/lib/store';

const models: { id: ModelType; name: string; description: string; provider: 'openai' | 'google' }[] = [
  { id: 'gpt-5.2', name: 'GPT-5.2', description: 'OpenAI 최신 모델', provider: 'openai' },
  { id: 'gemini-3-pro-preview', name: 'Gemini 3 Pro', description: 'Google AI 모델', provider: 'google' },
];

export function ModelSelector() {
  const [isOpen, setIsOpen] = useState(false);
  const { selectedModel, setSelectedModel } = useChatStore();
  const dropdownRef = useRef<HTMLDivElement>(null);

  const currentModel = models.find(m => m.id === selectedModel) || models[0];

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  return (
    <div ref={dropdownRef} className="relative">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className={cn(
          "flex items-center gap-2 px-3 py-2 rounded-lg",
          "bg-background-secondary",
          "border border-border",
          "hover:bg-background-tertiary hover:border-border-hover transition-all duration-200",
          isOpen && "border-border-hover shadow-glow"
        )}
      >
        <Sparkles className="w-4 h-4 text-accent" />
        <span className="text-sm font-medium">{currentModel.name}</span>
        <ChevronDown className={cn(
          "w-4 h-4 text-foreground-muted transition-transform duration-200",
          isOpen && "rotate-180"
        )} />
      </button>

      {isOpen && (
        <div
          className={cn(
            "absolute top-full mt-2 right-0 z-50",
            "w-64 p-2 rounded-xl",
            "bg-background-secondary shadow-lg",
            "border border-border",
            "animate-slide-up"
          )}
        >
          {models.map((model) => (
            <button
              key={model.id}
              onClick={() => {
                setSelectedModel(model.id);
                setIsOpen(false);
              }}
              className={cn(
                "w-full flex items-start gap-3 p-3 rounded-lg",
                "hover:bg-background-tertiary transition-colors",
                selectedModel === model.id && "bg-accent/5"
              )}
            >
              <div className="flex-1 text-left">
                <div className="flex items-center gap-2">
                  <span className="text-sm font-medium text-foreground">
                    {model.name}
                  </span>
                  <span className={cn(
                    "text-[10px] px-1.5 py-0.5 rounded-full",
                    model.provider === 'openai'
                      ? "bg-emerald-500/10 text-emerald-400"
                      : "bg-blue-500/10 text-blue-400"
                  )}>
                    {model.provider === 'openai' ? 'OpenAI' : 'Google'}
                  </span>
                </div>
                <p className="text-xs text-foreground-subtle mt-0.5">
                  {model.description}
                </p>
              </div>
              {selectedModel === model.id && (
                <Check className="w-4 h-4 text-accent flex-shrink-0" />
              )}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
