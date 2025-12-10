'use client';

import { useEffect, useState } from 'react';
import { FileText, MessageSquare, Database, Activity } from 'lucide-react';
import { cn } from '@/lib/utils';
import { getDocuments, getConversations, type Document, type Conversation } from '@/lib/api';
import { logger } from '@/lib/logger';

interface DashboardStats {
  totalDocuments: number;
  totalConversations: number;
  totalChunks: number;
  recentActivity: { type: string; message: string; time: string }[];
}

export default function AdminDashboardPage() {
  const [stats, setStats] = useState<DashboardStats>({
    totalDocuments: 0,
    totalConversations: 0,
    totalChunks: 0,
    recentActivity: [],
  });
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const [documents, conversations] = await Promise.all([
          getDocuments(),
          getConversations(),
        ]);

        const totalChunks = documents.reduce(
          (acc: number, doc: Document) => acc + (doc.chunk_count || 0),
          0
        );

        const recentActivity = [
          ...documents.slice(0, 3).map((doc: Document) => ({
            type: 'document',
            message: `문서 "${doc.filename}" 업로드됨`,
            time: new Date(doc.created_at).toLocaleDateString('ko-KR'),
          })),
          ...conversations.slice(0, 3).map((conv: Conversation) => ({
            type: 'conversation',
            message: `대화 "${conv.title || '새 대화'}" 생성됨`,
            time: new Date(conv.created_at).toLocaleDateString('ko-KR'),
          })),
        ].sort((a, b) => new Date(b.time).getTime() - new Date(a.time).getTime()).slice(0, 5);

        setStats({
          totalDocuments: documents.length,
          totalConversations: conversations.length,
          totalChunks,
          recentActivity,
        });
      } catch (error) {
        logger.error('Failed to fetch stats', 'Dashboard', error);
      } finally {
        setIsLoading(false);
      }
    };

    fetchStats();
  }, []);

  const statCards = [
    {
      label: '전체 문서',
      value: stats.totalDocuments,
      icon: FileText,
      color: 'text-accent',
      bgColor: 'bg-accent/10',
    },
    {
      label: '총 대화 수',
      value: stats.totalConversations,
      icon: MessageSquare,
      color: 'text-emerald-400',
      bgColor: 'bg-emerald-400/10',
    },
    {
      label: '벡터 청크',
      value: stats.totalChunks,
      icon: Database,
      color: 'text-blue-400',
      bgColor: 'bg-blue-400/10',
    },
  ];

  return (
    <div className="p-8">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-2xl font-serif font-semibold text-foreground">
          대시보드
        </h1>
        <p className="text-foreground-muted mt-1">
          RAG 시스템 현황을 확인하세요
        </p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        {statCards.map((stat) => (
          <div
            key={stat.label}
            className={cn(
              "p-6 rounded-2xl",
              "bg-background-secondary",
              "transition-all duration-200 hover:bg-background-tertiary"
            )}
          >
            <div className="flex items-center gap-4">
              <div className={cn("p-3 rounded-xl", stat.bgColor)}>
                <stat.icon className={cn("w-6 h-6", stat.color)} />
              </div>
              <div>
                <p className="text-foreground-muted text-sm">{stat.label}</p>
                <p className="text-2xl font-semibold text-foreground">
                  {isLoading ? (
                    <span className="inline-block w-12 h-7 bg-background-tertiary rounded animate-pulse" />
                  ) : (
                    stat.value.toLocaleString()
                  )}
                </p>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Recent Activity */}
      <div
        className={cn(
          "p-6 rounded-2xl",
          "bg-background-secondary"
        )}
      >
        <div className="flex items-center gap-3 mb-6">
          <Activity className="w-5 h-5 text-accent" />
          <h2 className="text-lg font-medium text-foreground">최근 활동</h2>
        </div>

        {isLoading ? (
          <div className="space-y-4">
            {[1, 2, 3].map((i) => (
              <div key={i} className="flex items-center gap-4">
                <div className="w-10 h-10 rounded-xl bg-background-tertiary animate-pulse" />
                <div className="flex-1">
                  <div className="w-48 h-4 bg-background-tertiary rounded animate-pulse mb-2" />
                  <div className="w-24 h-3 bg-background-tertiary rounded animate-pulse" />
                </div>
              </div>
            ))}
          </div>
        ) : stats.recentActivity.length === 0 ? (
          <p className="text-foreground-muted text-center py-8">
            아직 활동이 없습니다
          </p>
        ) : (
          <div className="space-y-4">
            {stats.recentActivity.map((activity) => (
              <div
                key={`${activity.type}-${activity.message}-${activity.time}`}
                className="flex items-center gap-4 p-3 rounded-xl hover:bg-background-tertiary transition-colors"
              >
                <div
                  className={cn(
                    "p-2.5 rounded-xl",
                    activity.type === 'document'
                      ? "bg-accent/10"
                      : "bg-emerald-400/10"
                  )}
                >
                  {activity.type === 'document' ? (
                    <FileText
                      className={cn(
                        "w-5 h-5",
                        activity.type === 'document'
                          ? "text-accent"
                          : "text-emerald-400"
                      )}
                    />
                  ) : (
                    <MessageSquare className="w-5 h-5 text-emerald-400" />
                  )}
                </div>
                <div className="flex-1">
                  <p className="text-sm text-foreground">{activity.message}</p>
                  <p className="text-xs text-foreground-subtle mt-0.5">
                    {activity.time}
                  </p>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
