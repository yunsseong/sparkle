'use client';

import { useEffect, useState } from 'react';
import { useRouter, usePathname } from 'next/navigation';
import Link from 'next/link';
import { FileText, Settings, LogOut, MessageSquare, BarChart3, FlaskConical, Sparkles, Menu, X } from 'lucide-react';
import { cn } from '@/lib/utils';
import { useAdminStore, toast } from '@/lib/store';
import { checkAuth, logout } from '@/lib/api';
import { ThemeToggle } from '@/components/ThemeToggle';
import { logger } from '@/lib/logger';

const navItems = [
  { href: '/admin', icon: BarChart3, label: '대시보드' },
  { href: '/admin/documents', icon: FileText, label: '문서 관리' },
  { href: '/admin/evaluations', icon: FlaskConical, label: 'RAG 평가' },
  { href: '/admin/settings', icon: Settings, label: '설정' },
];

export default function AdminLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const router = useRouter();
  const pathname = usePathname();
  const { isAuthenticated, setIsAuthenticated, setUser } = useAdminStore();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  useEffect(() => {
    const verifyAuth = async () => {
      try {
        const user = await checkAuth();
        setIsAuthenticated(true);
        setUser(user);
      } catch {
        if (pathname !== '/admin/login') {
          router.push('/admin/login');
        }
      }
    };

    if (pathname !== '/admin/login') {
      verifyAuth();
    }
  }, [pathname, router, setIsAuthenticated, setUser]);

  const handleLogout = async () => {
    try {
      await logout();
      setIsAuthenticated(false);
      setUser(null);
      router.push('/admin/login');
    } catch (error) {
      logger.error('Logout error', 'Auth', error);
      toast.error('로그아웃에 실패했습니다.');
    }
  };

  // Login page doesn't need admin layout
  if (pathname === '/admin/login') {
    return <>{children}</>;
  }

  if (!isAuthenticated) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="animate-pulse text-foreground-muted">인증 확인 중...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background flex flex-col md:flex-row">
      {/* Mobile Header */}
      <header className="md:hidden flex items-center justify-between p-4 bg-background-secondary border-b border-border">
        <button
          onClick={() => setSidebarOpen(true)}
          className="p-2 rounded-lg hover:bg-background-tertiary transition-colors"
          aria-label="메뉴 열기"
        >
          <Menu className="w-5 h-5 text-foreground-muted" />
        </button>
        <Sparkles className="w-6 h-6 text-accent" />
        <div className="flex items-center gap-1">
          <ThemeToggle />
          <Link
            href="/"
            className="p-2 rounded-lg hover:bg-background-tertiary transition-colors"
            aria-label="채팅으로 돌아가기"
          >
            <MessageSquare className="w-5 h-5 text-foreground-muted" />
          </Link>
        </div>
      </header>

      {/* Mobile Backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/50 z-30 md:hidden"
          onClick={() => setSidebarOpen(false)}
          aria-hidden="true"
        />
      )}

      {/* Sidebar */}
      <aside className={cn(
        "fixed md:static inset-y-0 left-0 z-40",
        "w-[280px] md:w-72 bg-background-secondary border-r border-border flex flex-col",
        "transform transition-transform duration-300 ease-out md:transform-none",
        sidebarOpen ? "translate-x-0" : "-translate-x-full md:translate-x-0"
      )}>
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-transparent">
          <Sparkles className="w-6 h-6 text-accent" aria-hidden="true" />
          <div className="flex items-center gap-1">
            <ThemeToggle />
            <Link
              href="/"
              aria-label="채팅으로 돌아가기"
              className="p-2 rounded-lg hover:bg-background-tertiary transition-colors"
            >
              <MessageSquare className="w-5 h-5 text-foreground-muted" aria-hidden="true" />
            </Link>
            <button
              onClick={handleLogout}
              aria-label="로그아웃"
              className="p-2 rounded-lg hover:bg-error/10 hover:text-error transition-colors"
            >
              <LogOut className="w-5 h-5 text-foreground-muted" aria-hidden="true" />
            </button>
            {/* Mobile Close Button */}
            <button
              onClick={() => setSidebarOpen(false)}
              className="p-2 rounded-lg hover:bg-background-tertiary transition-colors md:hidden"
              aria-label="메뉴 닫기"
            >
              <X className="w-5 h-5 text-foreground-muted" />
            </button>
          </div>
        </div>

        {/* Navigation */}
        <nav className="flex-1 p-4 space-y-1">
          {navItems.map((item) => {
            const isActive = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setSidebarOpen(false)}
                className={cn(
                  "flex items-center gap-3 px-4 py-3 rounded-xl",
                  "transition-all duration-200",
                  isActive
                    ? "bg-accent/10 text-accent"
                    : "text-foreground-muted hover:bg-background-tertiary hover:text-foreground"
                )}
              >
                <item.icon className="w-5 h-5" aria-hidden="true" />
                <span className="text-sm font-medium">{item.label}</span>
              </Link>
            );
          })}
        </nav>
      </aside>

      {/* Main Content */}
      <main className="flex-1 overflow-y-auto bg-background-main">
        {children}
      </main>
    </div>
  );
}
