'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { Sparkles, Eye, EyeOff, Lock, User } from 'lucide-react';
import { cn } from '@/lib/utils';
import { login } from '@/lib/api';
import { useAdminStore } from '@/lib/store';
import { ThemeToggle } from '@/components/ThemeToggle';

export default function AdminLoginPage() {
  const router = useRouter();
  const { setIsAuthenticated, setUser } = useAdminStore();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setIsLoading(true);

    try {
      const user = await login(username, password);
      setIsAuthenticated(true);
      setUser(user);
      router.push('/admin');
    } catch (err) {
      setError(err instanceof Error ? err.message : '로그인에 실패했습니다.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-background-main flex items-center justify-center p-4 relative">
      <div className="absolute top-4 right-4">
        <ThemeToggle />
      </div>
      <div className="w-full max-w-md">
        {/* Logo */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center mb-4">
            <Sparkles className="w-12 h-12 text-accent" />
          </div>
          <h1 className="text-2xl font-serif font-semibold gradient-text">
            Sparkle Admin
          </h1>
          <p className="text-sm text-foreground-muted mt-2">
            관리자 계정으로 로그인하세요
          </p>
        </div>

        {/* Login Form */}
        <form
          onSubmit={handleSubmit}
          className={cn(
            "p-8 rounded-2xl",
            "bg-background-secondary",
            "shadow-lg"
          )}
        >
          {/* Error Message */}
          {error && (
            <div className="mb-6 p-4 rounded-xl bg-error/10 text-error text-sm">
              {error}
            </div>
          )}

          {/* Username Field */}
          <div className="mb-6">
            <label className="block text-sm font-medium text-foreground-muted mb-2">
              사용자명
            </label>
            <div className="relative">
              <User className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-foreground-subtle" />
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="admin"
                className={cn(
                  "w-full pl-12 pr-4 py-3 rounded-xl",
                  "bg-background-tertiary",
                  "text-foreground placeholder-foreground-subtle",
                  "focus:ring-2 focus:ring-accent/20",
                  "transition-all duration-200 outline-none"
                )}
                required
              />
            </div>
          </div>

          {/* Password Field */}
          <div className="mb-6">
            <label className="block text-sm font-medium text-foreground-muted mb-2">
              비밀번호
            </label>
            <div className="relative">
              <Lock className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-foreground-subtle" />
              <input
                type={showPassword ? 'text' : 'password'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className={cn(
                  "w-full pl-12 pr-12 py-3 rounded-xl",
                  "bg-background-tertiary",
                  "text-foreground placeholder-foreground-subtle",
                  "focus:ring-2 focus:ring-accent/20",
                  "transition-all duration-200 outline-none"
                )}
                required
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-4 top-1/2 -translate-y-1/2 text-foreground-subtle hover:text-foreground transition-colors"
              >
                {showPassword ? (
                  <EyeOff className="w-5 h-5" />
                ) : (
                  <Eye className="w-5 h-5" />
                )}
              </button>
            </div>
          </div>

          {/* Submit Button */}
          <button
            type="submit"
            disabled={isLoading}
            className={cn(
              "w-full py-3 rounded-xl",
              "bg-accent text-background font-medium",
              "hover:bg-accent/90 transition-all duration-200",
              "disabled:opacity-50 disabled:cursor-not-allowed",
              "focus:ring-2 focus:ring-accent/50 focus:ring-offset-2 focus:ring-offset-background"
            )}
          >
            {isLoading ? (
              <span className="flex items-center justify-center gap-2">
                <span className="w-4 h-4 border-2 border-background/30 border-t-background rounded-full animate-spin" />
                로그인 중...
              </span>
            ) : (
              '로그인'
            )}
          </button>
        </form>

      </div>
    </div>
  );
}
