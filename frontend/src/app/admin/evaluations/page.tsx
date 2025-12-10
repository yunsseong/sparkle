'use client';

import { useEffect, useState, useCallback } from 'react';
import {
  Upload,
  Trash2,
  RefreshCw,
  CheckCircle,
  AlertCircle,
  BarChart3,
  FileJson,
  ChevronDown,
  ChevronUp
} from 'lucide-react';
import { cn, formatDate } from '@/lib/utils';
import { getEvaluations, createEvaluation, deleteEvaluation, type Evaluation } from '@/lib/api';
import { toast } from '@/lib/store';
import { logger } from '@/lib/logger';

import type { LucideIcon } from 'lucide-react';

type EvaluationStatus = 'running' | 'completed' | 'failed';

const statusConfig: Record<EvaluationStatus, { label: string; color: string; icon: LucideIcon }> = {
  running: { label: '실행 중', color: 'text-accent', icon: RefreshCw },
  completed: { label: '완료', color: 'text-success', icon: CheckCircle },
  failed: { label: '실패', color: 'text-error', icon: AlertCircle },
};

function MetricCard({ label, value, color }: { label: string; value: number; color: string }) {
  const percentage = Math.round(value * 100);
  return (
    <div className="flex flex-col items-center p-3 rounded-lg bg-background-tertiary">
      <span className="text-xs text-foreground-muted mb-1">{label}</span>
      <span className={cn("text-xl font-semibold", color)}>{percentage}%</span>
      <div className="w-full h-1.5 bg-background rounded-full mt-2 overflow-hidden">
        <div
          className={cn("h-full rounded-full transition-all duration-500", color.replace('text-', 'bg-'))}
          style={{ width: `${percentage}%` }}
        />
      </div>
    </div>
  );
}

export default function AdminEvaluationsPage() {
  const [evaluations, setEvaluations] = useState<Evaluation[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isUploading, setIsUploading] = useState(false);
  const [dragActive, setDragActive] = useState(false);
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const fetchEvaluations = useCallback(async () => {
    try {
      const data = await getEvaluations();
      setEvaluations(data);
    } catch (error) {
      logger.error('Failed to fetch evaluations', 'Evaluations', error);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchEvaluations();
  }, [fetchEvaluations]);

  // Poll for running evaluations
  useEffect(() => {
    const hasRunning = evaluations.some(e => e.status === 'running');
    if (!hasRunning) return;

    const interval = setInterval(fetchEvaluations, 5000);
    return () => clearInterval(interval);
  }, [evaluations, fetchEvaluations]);

  const handleFileUpload = async (files: FileList | null) => {
    if (!files || files.length === 0) return;

    const file = files[0];
    if (!file.name.endsWith('.json')) {
      toast.warning('JSON 파일만 업로드 가능합니다.');
      return;
    }

    setIsUploading(true);
    try {
      await createEvaluation(file);
      await fetchEvaluations();
    } catch (error) {
      logger.error('Failed to upload evaluation dataset', 'Evaluations', error);
      toast.error('평가 데이터셋 업로드에 실패했습니다.');
    } finally {
      setIsUploading(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm('이 평가를 삭제하시겠습니까?')) return;

    try {
      await deleteEvaluation(id);
      setEvaluations((prev) => prev.filter((e) => e.id !== id));
    } catch (error) {
      logger.error('Failed to delete evaluation', 'Evaluations', error);
      toast.error('평가 삭제에 실패했습니다.');
    }
  };

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    handleFileUpload(e.dataTransfer.files);
  };

  const toggleExpand = (id: string) => {
    setExpandedId(expandedId === id ? null : id);
  };

  const getScoreColor = (score: number) => {
    if (score >= 0.8) return 'text-success';
    if (score >= 0.6) return 'text-accent';
    if (score >= 0.4) return 'text-warning';
    return 'text-error';
  };

  return (
    <div className="p-8">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-serif font-semibold text-foreground">
            RAG 평가
          </h1>
          <p className="text-foreground-muted mt-1">
            RAGAS 메트릭으로 RAG 시스템의 품질을 평가하세요
          </p>
        </div>
        <button
          onClick={() => fetchEvaluations()}
          className={cn(
            "p-2.5 rounded-xl",
            "bg-background-secondary",
            "hover:bg-background-tertiary transition-all duration-200"
          )}
        >
          <RefreshCw className="w-5 h-5 text-foreground-muted" />
        </button>
      </div>

      {/* Upload Zone */}
      <div
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
        className={cn(
          "relative mb-8 p-8 rounded-2xl border-2 border-dashed",
          "transition-all duration-200",
          dragActive
            ? "border-accent bg-accent/5"
            : "border-border bg-background-secondary hover:border-accent/30"
        )}
      >
        <input
          type="file"
          accept=".json"
          onChange={(e) => handleFileUpload(e.target.files)}
          className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
          disabled={isUploading}
        />
        <div className="text-center">
          <Upload
            className={cn(
              "w-12 h-12 mx-auto mb-4",
              dragActive ? "text-accent" : "text-foreground-subtle"
            )}
          />
          <p className="text-foreground font-medium mb-2">
            {isUploading ? '업로드 중...' : '평가 데이터셋 업로드'}
          </p>
          <p className="text-sm text-foreground-muted">
            JSON 형식의 평가 데이터셋 파일
          </p>
        </div>
      </div>

      {/* Info Box */}
      <div className={cn(
        "mb-8 p-4 rounded-xl",
        "bg-accent/5"
      )}>
        <h3 className="text-sm font-medium text-accent mb-2">평가 데이터셋 형식</h3>
        <p className="text-xs text-foreground-muted mb-2">
          JSON 파일에 다음 형식의 데이터를 포함하세요:
        </p>
        <pre className="text-xs text-foreground-subtle bg-background-tertiary p-3 rounded-lg overflow-x-auto">
{`{
  "questions": ["질문1", "질문2", ...],
  "ground_truths": ["정답1", "정답2", ...],
  "contexts": [["문맥1-1", "문맥1-2"], ...]
}`}
        </pre>
      </div>

      {/* Evaluations List */}
      <div className="space-y-4">
        {isLoading ? (
          Array.from({ length: 2 }).map((_, i) => (
            <div
              key={i}
              className="p-4 rounded-xl bg-background-secondary animate-pulse"
            >
              <div className="flex items-center gap-4">
                <div className="w-12 h-12 rounded-xl bg-background-tertiary" />
                <div className="flex-1">
                  <div className="w-48 h-4 bg-background-tertiary rounded mb-2" />
                  <div className="w-32 h-3 bg-background-tertiary rounded" />
                </div>
              </div>
            </div>
          ))
        ) : evaluations.length === 0 ? (
          <div className="text-center py-16">
            <BarChart3 className="w-16 h-16 text-foreground-subtle mx-auto mb-4" />
            <p className="text-foreground-muted">
              아직 평가 기록이 없습니다
            </p>
          </div>
        ) : (
          evaluations.map((evaluation) => {
            const status = statusConfig[evaluation.status as EvaluationStatus] || statusConfig.running;
            const StatusIcon = status.icon;
            const isExpanded = expandedId === evaluation.id;

            return (
              <div
                key={evaluation.id}
                className={cn(
                  "rounded-xl",
                  "bg-background-secondary",
                  "hover:bg-background-tertiary transition-all duration-200"
                )}
              >
                {/* Main Row */}
                <div className="p-4">
                  <div className="flex items-center gap-4">
                    {/* Icon */}
                    <div className="p-3 rounded-xl bg-accent/10">
                      <FileJson className="w-6 h-6 text-accent" />
                    </div>

                    {/* Info */}
                    <div className="flex-1 min-w-0">
                      <h3 className="text-foreground font-medium truncate">
                        {evaluation.dataset_name}
                      </h3>
                      <p className="text-sm text-foreground-muted mt-0.5">
                        {formatDate(evaluation.created_at)}
                      </p>
                    </div>

                    {/* Overall Score (if completed) */}
                    {evaluation.status === 'completed' && evaluation.results && (
                      <div className="text-center px-4">
                        <p className="text-xs text-foreground-muted mb-1">종합 점수</p>
                        <p className={cn(
                          "text-2xl font-bold",
                          getScoreColor(evaluation.results.overall_score)
                        )}>
                          {Math.round(evaluation.results.overall_score * 100)}%
                        </p>
                      </div>
                    )}

                    {/* Status */}
                    <div className={cn("flex items-center gap-2", status.color)}>
                      <StatusIcon
                        className={cn(
                          "w-4 h-4",
                          evaluation.status === 'running' && "animate-spin"
                        )}
                      />
                      <span className="text-sm">{status.label}</span>
                    </div>

                    {/* Actions */}
                    <div className="flex items-center gap-1">
                      {evaluation.status === 'completed' && evaluation.results && (
                        <button
                          onClick={() => toggleExpand(evaluation.id)}
                          className={cn(
                            "p-2 rounded-lg",
                            "hover:bg-accent/10 hover:text-accent",
                            "transition-all duration-200"
                          )}
                          title={isExpanded ? "접기" : "상세 보기"}
                        >
                          {isExpanded ? (
                            <ChevronUp className="w-5 h-5" />
                          ) : (
                            <ChevronDown className="w-5 h-5" />
                          )}
                        </button>
                      )}
                      <button
                        onClick={() => handleDelete(evaluation.id)}
                        className={cn(
                          "p-2 rounded-lg",
                          "hover:bg-error/10 hover:text-error",
                          "transition-all duration-200"
                        )}
                        title="삭제"
                      >
                        <Trash2 className="w-5 h-5" />
                      </button>
                    </div>
                  </div>
                </div>

                {/* Expanded Details */}
                {isExpanded && evaluation.results && (
                  <div className="px-4 pb-4 mt-2 pt-4">
                    <h4 className="text-sm font-medium text-foreground-muted mb-4">
                      RAGAS 메트릭
                    </h4>
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                      <MetricCard
                        label="Faithfulness"
                        value={evaluation.results.faithfulness}
                        color={getScoreColor(evaluation.results.faithfulness)}
                      />
                      <MetricCard
                        label="Answer Relevancy"
                        value={evaluation.results.answer_relevancy}
                        color={getScoreColor(evaluation.results.answer_relevancy)}
                      />
                      <MetricCard
                        label="Context Precision"
                        value={evaluation.results.context_precision}
                        color={getScoreColor(evaluation.results.context_precision)}
                      />
                      <MetricCard
                        label="Context Recall"
                        value={evaluation.results.context_recall}
                        color={getScoreColor(evaluation.results.context_recall)}
                      />
                    </div>

                    {/* Metric Descriptions */}
                    <div className="mt-4 grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
                      <div className="p-3 rounded-lg bg-background-tertiary">
                        <span className="font-medium text-foreground">Faithfulness</span>
                        <p className="text-foreground-muted mt-1">
                          생성된 답변이 제공된 컨텍스트에 얼마나 충실한지 측정
                        </p>
                      </div>
                      <div className="p-3 rounded-lg bg-background-tertiary">
                        <span className="font-medium text-foreground">Answer Relevancy</span>
                        <p className="text-foreground-muted mt-1">
                          답변이 질문에 얼마나 관련성이 있는지 측정
                        </p>
                      </div>
                      <div className="p-3 rounded-lg bg-background-tertiary">
                        <span className="font-medium text-foreground">Context Precision</span>
                        <p className="text-foreground-muted mt-1">
                          검색된 컨텍스트의 정확도 (관련 정보 비율)
                        </p>
                      </div>
                      <div className="p-3 rounded-lg bg-background-tertiary">
                        <span className="font-medium text-foreground">Context Recall</span>
                        <p className="text-foreground-muted mt-1">
                          필요한 정보 중 검색된 비율 (재현율)
                        </p>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
