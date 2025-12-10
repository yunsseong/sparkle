'use client';

import { useEffect, useState, useCallback } from 'react';
import {
  Upload,
  FileText,
  Trash2,
  RefreshCw,
  Search,
  CheckCircle,
  Clock,
  AlertCircle,
  X,
  Link,
  RotateCcw,
  Globe
} from 'lucide-react';
import { cn, formatDate, formatFileSize } from '@/lib/utils';
import { getDocuments, uploadDocument, deleteDocument, uploadDocumentUrl, reprocessDocument, type Document } from '@/lib/api';
import { toast } from '@/lib/store';
import { logger } from '@/lib/logger';

import type { LucideIcon } from 'lucide-react';

type DocumentStatus = 'pending' | 'processing' | 'completed' | 'failed';

const statusConfig: Record<DocumentStatus, { label: string; color: string; bgColor: string; icon: LucideIcon }> = {
  pending: { label: '대기 중', color: 'text-foreground-muted', bgColor: 'bg-foreground-muted', icon: Clock },
  processing: { label: '처리 중', color: 'text-accent', bgColor: 'bg-accent', icon: RefreshCw },
  completed: { label: '완료', color: 'text-success', bgColor: 'bg-success', icon: CheckCircle },
  failed: { label: '실패', color: 'text-error', bgColor: 'bg-error', icon: AlertCircle },
};

export default function AdminDocumentsPage() {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isUploading, setIsUploading] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [dragActive, setDragActive] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<string | null>(null);
  const [showUrlInput, setShowUrlInput] = useState(false);
  const [urlInput, setUrlInput] = useState('');
  const [isAddingUrl, setIsAddingUrl] = useState(false);
  const [reprocessingId, setReprocessingId] = useState<string | null>(null);

  const fetchDocuments = useCallback(async () => {
    try {
      const data = await getDocuments();
      setDocuments(data);
    } catch (error) {
      logger.error('Failed to fetch documents', 'Documents', error);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDocuments();
  }, [fetchDocuments]);

  // Auto-refresh when there are processing documents
  useEffect(() => {
    const hasProcessing = documents.some(
      (doc) => doc.status === 'processing' || doc.status === 'pending'
    );

    if (hasProcessing) {
      const interval = setInterval(() => {
        fetchDocuments();
      }, 2000); // Refresh every 2 seconds

      return () => clearInterval(interval);
    }
  }, [documents, fetchDocuments]);

  const handleFileUpload = async (files: FileList | null) => {
    if (!files || files.length === 0) return;

    setIsUploading(true);
    setUploadProgress(`0/${files.length} 파일 업로드 중...`);

    try {
      for (let i = 0; i < files.length; i++) {
        setUploadProgress(`${i + 1}/${files.length} 파일 업로드 중...`);
        await uploadDocument(files[i]);
      }
      await fetchDocuments();
    } catch (error) {
      logger.error('Failed to upload document', 'Documents', error);
      toast.error('파일 업로드에 실패했습니다.');
    } finally {
      setIsUploading(false);
      setUploadProgress(null);
    }
  };

  const handleUrlSubmit = async () => {
    if (!urlInput.trim()) return;

    setIsAddingUrl(true);
    try {
      await uploadDocumentUrl(urlInput.trim());
      setUrlInput('');
      setShowUrlInput(false);
      await fetchDocuments();
    } catch (error) {
      logger.error('Failed to add URL', 'Documents', error);
      toast.error('URL 추가에 실패했습니다.');
    } finally {
      setIsAddingUrl(false);
    }
  };

  const handleReprocess = async (id: string) => {
    setReprocessingId(id);
    try {
      await reprocessDocument(id);
      await fetchDocuments();
    } catch (error) {
      logger.error('Failed to reprocess document', 'Documents', error);
      toast.error('재처리에 실패했습니다.');
    } finally {
      setReprocessingId(null);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm('이 문서를 삭제하시겠습니까?')) return;

    try {
      await deleteDocument(id);
      setDocuments((prev) => prev.filter((doc) => doc.id !== id));
    } catch (error) {
      logger.error('Failed to delete document', 'Documents', error);
      toast.error('문서 삭제에 실패했습니다.');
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

  const filteredDocuments = documents.filter((doc) =>
    doc.original_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    doc.filename.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="p-4 md:p-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6 md:mb-8">
        <div>
          <h1 className="text-xl md:text-2xl font-serif font-semibold text-foreground">
            문서 관리
          </h1>
          <p className="text-foreground-muted mt-1 text-sm md:text-base">
            RAG 시스템에 사용할 문서를 관리하세요
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setShowUrlInput(!showUrlInput)}
            className={cn(
              "flex items-center gap-2 px-4 py-2.5 rounded-xl",
              "bg-background-secondary",
              "hover:bg-background-tertiary transition-all duration-200",
              "text-foreground-muted hover:text-foreground"
            )}
          >
            <Link className="w-4 h-4" />
            URL 추가
          </button>
          <button
            onClick={() => fetchDocuments()}
            className={cn(
              "p-2.5 rounded-xl",
              "bg-background-secondary",
              "hover:bg-background-tertiary transition-all duration-200"
            )}
          >
            <RefreshCw className="w-5 h-5 text-foreground-muted" />
          </button>
        </div>
      </div>

      {/* URL Input */}
      {showUrlInput && (
        <div className={cn(
          "mb-6 p-4 rounded-xl",
          "bg-background-secondary"
        )}>
          <label className="block text-sm font-medium text-foreground-muted mb-2">
            웹 페이지 URL
          </label>
          <div className="flex gap-2">
            <input
              type="url"
              value={urlInput}
              onChange={(e) => setUrlInput(e.target.value)}
              placeholder="https://example.com/document"
              className={cn(
                "flex-1 px-4 py-3 rounded-xl",
                "bg-background-tertiary",
                "text-foreground placeholder-foreground-subtle",
                "focus:ring-2 focus:ring-accent/20",
                "transition-all duration-200 outline-none"
              )}
            />
            <button
              onClick={handleUrlSubmit}
              disabled={!urlInput.trim() || isAddingUrl}
              className={cn(
                "px-6 py-3 rounded-xl",
                "bg-accent text-background font-medium",
                "hover:bg-accent/90 transition-all duration-200",
                "disabled:opacity-50 disabled:cursor-not-allowed"
              )}
            >
              {isAddingUrl ? (
                <RefreshCw className="w-5 h-5 animate-spin" />
              ) : (
                '추가'
              )}
            </button>
            <button
              onClick={() => {
                setShowUrlInput(false);
                setUrlInput('');
              }}
              className={cn(
                "px-4 py-3 rounded-xl",
                "bg-background-tertiary",
                "hover:bg-background-secondary transition-all duration-200"
              )}
            >
              <X className="w-5 h-5 text-foreground-muted" />
            </button>
          </div>
        </div>
      )}

      {/* Upload Zone */}
      <div
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
        className={cn(
          "relative mb-6 md:mb-8 p-6 md:p-8 rounded-2xl border-2 border-dashed",
          "transition-all duration-200",
          dragActive
            ? "border-accent bg-accent/5"
            : "border-border bg-background-secondary hover:border-accent/30"
        )}
      >
        <input
          type="file"
          multiple
          accept=".pdf,.docx,.pptx,.txt,.md"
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
            {isUploading ? uploadProgress : '파일을 드래그하거나 클릭하여 업로드'}
          </p>
          <p className="text-sm text-foreground-muted">
            PDF, DOCX, PPTX, TXT, MD 파일 지원
          </p>
        </div>
      </div>

      {/* Search */}
      <div className="relative mb-6">
        <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-foreground-subtle" />
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder="문서 검색..."
          className={cn(
            "w-full pl-12 pr-4 py-3 rounded-xl",
            "bg-background-secondary",
            "text-foreground placeholder-foreground-subtle",
            "focus:ring-2 focus:ring-accent/20",
            "transition-all duration-200 outline-none"
          )}
        />
        {searchQuery && (
          <button
            onClick={() => setSearchQuery('')}
            className="absolute right-4 top-1/2 -translate-y-1/2"
          >
            <X className="w-5 h-5 text-foreground-subtle hover:text-foreground" />
          </button>
        )}
      </div>

      {/* Documents List */}
      <div className="space-y-3">
        {isLoading ? (
          Array.from({ length: 3 }).map((_, i) => (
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
        ) : filteredDocuments.length === 0 ? (
          <div className="text-center py-16">
            <FileText className="w-16 h-16 text-foreground-subtle mx-auto mb-4" />
            <p className="text-foreground-muted">
              {searchQuery ? '검색 결과가 없습니다' : '업로드된 문서가 없습니다'}
            </p>
          </div>
        ) : (
          filteredDocuments.map((doc) => {
            const status = statusConfig[doc.status as DocumentStatus] || statusConfig.pending;
            const StatusIcon = status.icon;
            const isUrl = doc.file_type === 'url';

            return (
              <div
                key={doc.id}
                className={cn(
                  "group p-4 rounded-xl",
                  "bg-background-secondary",
                  "hover:bg-background-tertiary transition-all duration-200"
                )}
              >
                <div className="flex items-center gap-4">
                  {/* Icon */}
                  <div className={cn(
                    "p-3 rounded-xl",
                    isUrl ? "bg-blue-500/10" : "bg-accent/10"
                  )}>
                    {isUrl ? (
                      <Globe className="w-6 h-6 text-blue-500" />
                    ) : (
                      <FileText className="w-6 h-6 text-accent" />
                    )}
                  </div>

                  {/* Info */}
                  <div className="flex-1 min-w-0">
                    <h3 className="text-foreground font-medium truncate">
                      {doc.original_name}
                    </h3>
                    <div className="flex items-center gap-3 mt-1 text-sm text-foreground-muted">
                      {!isUrl && <span>{formatFileSize(doc.file_size)}</span>}
                      {!isUrl && <span>•</span>}
                      <span>{doc.chunk_count || 0} 청크</span>
                      <span>•</span>
                      <span>{formatDate(doc.created_at)}</span>
                    </div>
                    {doc.error_message && (
                      <p className="text-xs text-error mt-1 truncate">
                        {doc.error_message}
                      </p>
                    )}
                  </div>

                  {/* Status */}
                  <div className="flex flex-col items-end gap-1 min-w-[140px]">
                    <div className={cn("flex items-center gap-2", status.color)}>
                      <StatusIcon
                        className={cn(
                          "w-4 h-4",
                          doc.status === 'processing' && "animate-spin"
                        )}
                      />
                      <span className="text-sm">
                        {doc.status === 'processing' && doc.progress !== undefined
                          ? `${doc.progress}%`
                          : status.label
                        }
                      </span>
                    </div>
                    {/* Progress bar for processing documents */}
                    {doc.status === 'processing' && doc.progress !== undefined && (
                      <div className="w-full">
                        <div className="h-1.5 bg-background-tertiary rounded-full overflow-hidden">
                          <div
                            className={cn(
                              "h-full rounded-full transition-all duration-300",
                              status.bgColor
                            )}
                            style={{ width: `${doc.progress}%` }}
                          />
                        </div>
                        {doc.progress_message && (
                          <p className="text-xs text-foreground-muted mt-0.5 text-right truncate max-w-[140px]">
                            {doc.progress_message}
                          </p>
                        )}
                      </div>
                    )}
                  </div>

                  {/* Actions */}
                  <div className="flex items-center gap-1">
                    {/* Reprocess Button - shown for failed or completed */}
                    {(doc.status === 'failed' || doc.status === 'completed') && (
                      <button
                        onClick={() => handleReprocess(doc.id)}
                        disabled={reprocessingId === doc.id}
                        className={cn(
                          "p-2 rounded-lg",
                          "opacity-0 group-hover:opacity-100",
                          "hover:bg-accent/10 hover:text-accent",
                          "transition-all duration-200",
                          "disabled:opacity-50"
                        )}
                        title="재처리"
                      >
                        <RotateCcw className={cn(
                          "w-5 h-5",
                          reprocessingId === doc.id && "animate-spin"
                        )} />
                      </button>
                    )}

                    {/* Delete Button */}
                    <button
                      onClick={() => handleDelete(doc.id)}
                      className={cn(
                        "p-2 rounded-lg",
                        "opacity-0 group-hover:opacity-100",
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
            );
          })
        )}
      </div>
    </div>
  );
}
