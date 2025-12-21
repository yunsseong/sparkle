'use client';

import { useEffect, useState } from 'react';
import { Key, Eye, EyeOff, Save, Check, AlertCircle, Trash2, TestTube, Settings2, Lock } from 'lucide-react';
import { cn } from '@/lib/utils';
import { getApiKeyStatus, updateApiKey, deleteApiKey, testApiKey, updateDefaultModel, getRAGSettings, updateRAGSettings, changePassword, type ApiKeyStatus, type RAGSettings } from '@/lib/api';
import { toast } from '@/lib/store';
import { logger } from '@/lib/logger';

interface ApiKeyInput {
  openai: string;
  google: string;
  cohere: string;
}

export default function AdminSettingsPage() {
  const [status, setStatus] = useState<ApiKeyStatus>({
    openai: false,
    google: false,
    cohere: false,
    default_model: 'gpt-5.2',
  });
  const [apiKeys, setApiKeys] = useState<ApiKeyInput>({
    openai: '',
    google: '',
    cohere: '',
  });
  const [showKeys, setShowKeys] = useState({
    openai: false,
    google: false,
    cohere: false,
  });
  const [isLoading, setIsLoading] = useState(true);
  const [savingProvider, setSavingProvider] = useState<string | null>(null);
  const [testingProvider, setTestingProvider] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<{ provider: string; valid: boolean; error?: string } | null>(null);
  const [ragSettings, setRagSettings] = useState<RAGSettings>({
    chunk_size: 800,
    chunk_overlap: 150,
    top_k_retrieval: 30,
    top_k_rerank: 8,
  });
  const [savingRag, setSavingRag] = useState(false);
  const [passwordForm, setPasswordForm] = useState({
    current: '',
    new: '',
    confirm: '',
  });
  const [showPasswords, setShowPasswords] = useState({
    current: false,
    new: false,
    confirm: false,
  });
  const [savingPassword, setSavingPassword] = useState(false);

  useEffect(() => {
    const fetchStatus = async () => {
      try {
        const [apiStatus, ragData] = await Promise.all([
          getApiKeyStatus(),
          getRAGSettings(),
        ]);
        setStatus(apiStatus);
        setRagSettings(ragData);
      } catch (error) {
        logger.error('Failed to fetch settings', 'Settings', error);
      } finally {
        setIsLoading(false);
      }
    };

    fetchStatus();
  }, []);

  const handleSaveKey = async (provider: 'openai' | 'google' | 'cohere') => {
    const key = apiKeys[provider];
    if (!key.trim()) return;

    setSavingProvider(provider);
    try {
      await updateApiKey(provider, key);
      setStatus((prev) => ({ ...prev, [provider]: true }));
      setApiKeys((prev) => ({ ...prev, [provider]: '' }));
    } catch (error) {
      logger.error(`Failed to save ${provider} API key`, 'Settings', error);
      toast.error(`${provider.toUpperCase()} API 키 저장에 실패했습니다.`);
    } finally {
      setSavingProvider(null);
    }
  };

  const handleDeleteKey = async (provider: 'openai' | 'google' | 'cohere') => {
    if (!confirm(`${provider.toUpperCase()} API 키를 삭제하시겠습니까?`)) return;

    try {
      await deleteApiKey(provider);
      setStatus((prev) => ({ ...prev, [provider]: false }));
    } catch (error) {
      logger.error(`Failed to delete ${provider} API key`, 'Settings', error);
      toast.error(`${provider.toUpperCase()} API 키 삭제에 실패했습니다.`);
    }
  };

  const handleTestKey = async (provider: 'openai' | 'google') => {
    const key = apiKeys[provider];
    if (!key.trim()) return;

    setTestingProvider(provider);
    setTestResult(null);
    try {
      const result = await testApiKey(provider, key);
      setTestResult({ provider, valid: result.valid, error: result.error });
    } catch {
      setTestResult({ provider, valid: false, error: 'Test failed' });
    } finally {
      setTestingProvider(null);
    }
  };

  const handleDefaultModelChange = async (model: string) => {
    try {
      await updateDefaultModel(model);
      setStatus((prev) => ({ ...prev, default_model: model }));
    } catch (error) {
      logger.error('Failed to update default model', 'Settings', error);
      toast.error('기본 모델 변경에 실패했습니다.');
    }
  };

  const handleSaveRagSettings = async () => {
    setSavingRag(true);
    try {
      await updateRAGSettings(ragSettings);
    } catch (error) {
      logger.error('Failed to save RAG settings', 'Settings', error);
      toast.error('RAG 설정 저장에 실패했습니다.');
    } finally {
      setSavingRag(false);
    }
  };

  const handleChangePassword = async () => {
    if (!passwordForm.current || !passwordForm.new || !passwordForm.confirm) {
      toast.error('모든 필드를 입력해주세요.');
      return;
    }
    if (passwordForm.new !== passwordForm.confirm) {
      toast.error('새 비밀번호가 일치하지 않습니다.');
      return;
    }
    if (passwordForm.new.length < 8) {
      toast.error('비밀번호는 최소 8자 이상이어야 합니다.');
      return;
    }

    setSavingPassword(true);
    try {
      await changePassword(passwordForm.current, passwordForm.new);
      toast.success('비밀번호가 변경되었습니다.');
      setPasswordForm({ current: '', new: '', confirm: '' });
    } catch (error: unknown) {
      logger.error('Failed to change password', 'Settings', error);
      const err = error as { message?: string };
      if (err.message?.includes('incorrect')) {
        toast.error('현재 비밀번호가 올바르지 않습니다.');
      } else {
        toast.error('비밀번호 변경에 실패했습니다.');
      }
    } finally {
      setSavingPassword(false);
    }
  };

  if (isLoading) {
    return (
      <div className="p-8">
        <div className="animate-pulse space-y-6">
          <div className="w-48 h-8 bg-background-secondary rounded" />
          <div className="space-y-4">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-24 bg-background-secondary rounded-xl" />
            ))}
          </div>
        </div>
      </div>
    );
  }

  const providers = [
    { id: 'openai' as const, name: 'OpenAI', placeholder: 'sk-...' },
    { id: 'google' as const, name: 'Google AI', placeholder: 'AI...' },
    { id: 'cohere' as const, name: 'Cohere', placeholder: '...' },
  ];

  return (
    <div className="p-8 max-w-3xl">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-2xl font-serif font-semibold text-foreground">
          설정
        </h1>
        <p className="text-foreground-muted mt-1">
          API 키 및 모델 설정을 관리하세요
        </p>
      </div>

      {/* API Keys Section */}
      <div className="mb-8">
        <h2 className="text-lg font-medium text-foreground mb-4 flex items-center gap-2">
          <Key className="w-5 h-5 text-accent" />
          API 키
        </h2>

        <div className="space-y-4">
          {providers.map((provider) => (
            <div
              key={provider.id}
              className={cn(
                "p-4 rounded-xl",
                "bg-background-secondary"
              )}
            >
              <div className="flex items-center justify-between mb-2">
                <label className="text-sm font-medium text-foreground-muted">
                  {provider.name} API Key
                </label>
                <div className="flex items-center gap-2">
                  {status[provider.id] ? (
                    <>
                      <span className="flex items-center gap-1 text-success text-xs">
                        <Check className="w-3 h-3" />
                        설정됨
                      </span>
                      <button
                        onClick={() => handleDeleteKey(provider.id)}
                        className="p-1 text-foreground-subtle hover:text-error transition-colors"
                        title="삭제"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </>
                  ) : (
                    <span className="text-foreground-subtle text-xs">미설정</span>
                  )}
                </div>
              </div>

              <div className="flex gap-2">
                <div className="relative flex-1">
                  <input
                    type={showKeys[provider.id] ? 'text' : 'password'}
                    value={apiKeys[provider.id]}
                    onChange={(e) => setApiKeys((prev) => ({ ...prev, [provider.id]: e.target.value }))}
                    placeholder={status[provider.id] ? '새 키로 업데이트...' : provider.placeholder}
                    className={cn(
                      "w-full pr-10 px-4 py-3 rounded-xl",
                      "bg-background-tertiary",
                      "text-foreground placeholder-foreground-subtle",
                      "focus:ring-2 focus:ring-accent/20",
                      "transition-all duration-200 outline-none font-mono text-sm"
                    )}
                  />
                  <button
                    type="button"
                    onClick={() => setShowKeys((prev) => ({ ...prev, [provider.id]: !prev[provider.id] }))}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-foreground-subtle hover:text-foreground transition-colors"
                  >
                    {showKeys[provider.id] ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>

                {(provider.id === 'openai' || provider.id === 'google') && (
                  <button
                    onClick={() => handleTestKey(provider.id)}
                    disabled={!apiKeys[provider.id] || testingProvider === provider.id}
                    className={cn(
                      "px-3 py-2 rounded-xl",
                      "bg-background-tertiary",
                      "text-foreground-muted hover:text-foreground hover:bg-background-secondary",
                      "disabled:opacity-50 disabled:cursor-not-allowed",
                      "transition-all duration-200"
                    )}
                    title="테스트"
                  >
                    {testingProvider === provider.id ? (
                      <span className="w-4 h-4 border-2 border-foreground-subtle/30 border-t-foreground-subtle rounded-full animate-spin block" />
                    ) : (
                      <TestTube className="w-4 h-4" />
                    )}
                  </button>
                )}

                <button
                  onClick={() => handleSaveKey(provider.id)}
                  disabled={!apiKeys[provider.id] || savingProvider === provider.id}
                  className={cn(
                    "px-4 py-2 rounded-xl",
                    "bg-accent text-background font-medium",
                    "hover:bg-accent/90",
                    "disabled:opacity-50 disabled:cursor-not-allowed",
                    "transition-all duration-200"
                  )}
                >
                  {savingProvider === provider.id ? (
                    <span className="w-4 h-4 border-2 border-background/30 border-t-background rounded-full animate-spin block" />
                  ) : (
                    <Save className="w-4 h-4" />
                  )}
                </button>
              </div>

              {testResult && testResult.provider === provider.id && (
                <div className={cn(
                  "mt-2 text-xs flex items-center gap-1",
                  testResult.valid ? "text-success" : "text-error"
                )}>
                  {testResult.valid ? (
                    <>
                      <Check className="w-3 h-3" />
                      유효한 API 키입니다
                    </>
                  ) : (
                    <>
                      <AlertCircle className="w-3 h-3" />
                      {testResult.error || '유효하지 않은 API 키입니다'}
                    </>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Default Model Section */}
      <div className="mb-8">
        <h2 className="text-lg font-medium text-foreground mb-4">
          기본 모델
        </h2>

        <div className={cn(
          "p-4 rounded-xl",
          "bg-background-secondary"
        )}>
          <label className="block text-sm font-medium text-foreground-muted mb-2">
            채팅에 사용할 기본 LLM 모델
          </label>
          <select
            value={status.default_model}
            onChange={(e) => handleDefaultModelChange(e.target.value)}
            className={cn(
              "w-full px-4 py-3 rounded-xl",
              "bg-background-tertiary",
              "text-foreground",
              "focus:ring-2 focus:ring-accent/20",
              "transition-all duration-200 outline-none"
            )}
          >
            <option value="gpt-5.2">GPT-5.2</option>
            <option value="gemini-3-pro-preview">Gemini 3 Pro</option>
          </select>
        </div>
      </div>

      {/* RAG Settings Section */}
      <div className="mb-8">
        <h2 className="text-lg font-medium text-foreground mb-4 flex items-center gap-2">
          <Settings2 className="w-5 h-5 text-accent" />
          RAG 설정
        </h2>

        <div className={cn(
          "p-4 rounded-xl space-y-4",
          "bg-background-secondary"
        )}>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-foreground-muted mb-2">
                청크 사이즈 (100-4000)
              </label>
              <input
                type="number"
                value={ragSettings.chunk_size}
                onChange={(e) => setRagSettings((prev) => ({ ...prev, chunk_size: Math.max(100, Math.min(4000, parseInt(e.target.value) || 800)) }))}
                min={100}
                max={4000}
                className={cn(
                  "w-full px-4 py-3 rounded-xl",
                  "bg-background-tertiary",
                  "text-foreground",
                  "focus:ring-2 focus:ring-accent/20",
                  "transition-all duration-200 outline-none",
                  "border border-border"
                )}
              />
              <p className="text-xs text-foreground-subtle mt-1">
                문서 분할 시 각 청크의 크기 (문자 수)
              </p>
            </div>

            <div>
              <label className="block text-sm font-medium text-foreground-muted mb-2">
                청크 오버랩 (0-1000)
              </label>
              <input
                type="number"
                value={ragSettings.chunk_overlap}
                onChange={(e) => setRagSettings((prev) => ({ ...prev, chunk_overlap: Math.max(0, Math.min(1000, parseInt(e.target.value) || 150)) }))}
                min={0}
                max={1000}
                className={cn(
                  "w-full px-4 py-3 rounded-xl",
                  "bg-background-tertiary",
                  "text-foreground",
                  "focus:ring-2 focus:ring-accent/20",
                  "transition-all duration-200 outline-none",
                  "border border-border"
                )}
              />
              <p className="text-xs text-foreground-subtle mt-1">
                연속 청크 간 겹치는 문자 수
              </p>
            </div>

            <div>
              <label className="block text-sm font-medium text-foreground-muted mb-2">
                검색 후보 수 (5-100)
              </label>
              <input
                type="number"
                value={ragSettings.top_k_retrieval}
                onChange={(e) => setRagSettings((prev) => ({ ...prev, top_k_retrieval: Math.max(5, Math.min(100, parseInt(e.target.value) || 30)) }))}
                min={5}
                max={100}
                className={cn(
                  "w-full px-4 py-3 rounded-xl",
                  "bg-background-tertiary",
                  "text-foreground",
                  "focus:ring-2 focus:ring-accent/20",
                  "transition-all duration-200 outline-none",
                  "border border-border"
                )}
              />
              <p className="text-xs text-foreground-subtle mt-1">
                하이브리드 검색에서 가져올 후보 수
              </p>
            </div>

            <div>
              <label className="block text-sm font-medium text-foreground-muted mb-2">
                최종 컨텍스트 수 (1-20)
              </label>
              <input
                type="number"
                value={ragSettings.top_k_rerank}
                onChange={(e) => setRagSettings((prev) => ({ ...prev, top_k_rerank: Math.max(1, Math.min(20, parseInt(e.target.value) || 8)) }))}
                min={1}
                max={20}
                className={cn(
                  "w-full px-4 py-3 rounded-xl",
                  "bg-background-tertiary",
                  "text-foreground",
                  "focus:ring-2 focus:ring-accent/20",
                  "transition-all duration-200 outline-none",
                  "border border-border"
                )}
              />
              <p className="text-xs text-foreground-subtle mt-1">
                LLM에 전달할 최종 컨텍스트 수
              </p>
            </div>
          </div>

          <div className="pt-2">
            <button
              onClick={handleSaveRagSettings}
              disabled={savingRag}
              className={cn(
                "px-4 py-2 rounded-xl",
                "bg-accent text-background font-medium",
                "hover:bg-accent/90",
                "disabled:opacity-50 disabled:cursor-not-allowed",
                "transition-all duration-200",
                "flex items-center gap-2"
              )}
            >
              {savingRag ? (
                <span className="w-4 h-4 border-2 border-background/30 border-t-background rounded-full animate-spin" />
              ) : (
                <Save className="w-4 h-4" />
              )}
              저장
            </button>
            <p className="text-xs text-foreground-subtle mt-2">
              ⚠️ 청크 설정 변경은 새로 업로드하는 문서에만 적용됩니다
            </p>
          </div>
        </div>
      </div>

      {/* Password Change Section */}
      <div className="mb-8">
        <h2 className="text-lg font-medium text-foreground mb-4 flex items-center gap-2">
          <Lock className="w-5 h-5 text-accent" />
          비밀번호 변경
        </h2>

        <div className={cn(
          "p-4 rounded-xl space-y-4",
          "bg-background-secondary"
        )}>
          {/* Current Password */}
          <div>
            <label className="block text-sm font-medium text-foreground-muted mb-2">
              현재 비밀번호
            </label>
            <div className="relative">
              <input
                type={showPasswords.current ? 'text' : 'password'}
                value={passwordForm.current}
                onChange={(e) => setPasswordForm((prev) => ({ ...prev, current: e.target.value }))}
                placeholder="현재 비밀번호 입력"
                className={cn(
                  "w-full pr-10 px-4 py-3 rounded-xl",
                  "bg-background-tertiary",
                  "text-foreground placeholder-foreground-subtle",
                  "focus:ring-2 focus:ring-accent/20",
                  "transition-all duration-200 outline-none"
                )}
              />
              <button
                type="button"
                onClick={() => setShowPasswords((prev) => ({ ...prev, current: !prev.current }))}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-foreground-subtle hover:text-foreground transition-colors"
              >
                {showPasswords.current ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>

          {/* New Password */}
          <div>
            <label className="block text-sm font-medium text-foreground-muted mb-2">
              새 비밀번호
            </label>
            <div className="relative">
              <input
                type={showPasswords.new ? 'text' : 'password'}
                value={passwordForm.new}
                onChange={(e) => setPasswordForm((prev) => ({ ...prev, new: e.target.value }))}
                placeholder="새 비밀번호 입력 (최소 8자)"
                className={cn(
                  "w-full pr-10 px-4 py-3 rounded-xl",
                  "bg-background-tertiary",
                  "text-foreground placeholder-foreground-subtle",
                  "focus:ring-2 focus:ring-accent/20",
                  "transition-all duration-200 outline-none"
                )}
              />
              <button
                type="button"
                onClick={() => setShowPasswords((prev) => ({ ...prev, new: !prev.new }))}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-foreground-subtle hover:text-foreground transition-colors"
              >
                {showPasswords.new ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>

          {/* Confirm Password */}
          <div>
            <label className="block text-sm font-medium text-foreground-muted mb-2">
              새 비밀번호 확인
            </label>
            <div className="relative">
              <input
                type={showPasswords.confirm ? 'text' : 'password'}
                value={passwordForm.confirm}
                onChange={(e) => setPasswordForm((prev) => ({ ...prev, confirm: e.target.value }))}
                placeholder="새 비밀번호 다시 입력"
                className={cn(
                  "w-full pr-10 px-4 py-3 rounded-xl",
                  "bg-background-tertiary",
                  "text-foreground placeholder-foreground-subtle",
                  "focus:ring-2 focus:ring-accent/20",
                  "transition-all duration-200 outline-none",
                  passwordForm.confirm && passwordForm.new !== passwordForm.confirm && "ring-2 ring-error/50"
                )}
              />
              <button
                type="button"
                onClick={() => setShowPasswords((prev) => ({ ...prev, confirm: !prev.confirm }))}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-foreground-subtle hover:text-foreground transition-colors"
              >
                {showPasswords.confirm ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
            {passwordForm.confirm && passwordForm.new !== passwordForm.confirm && (
              <p className="text-xs text-error mt-1 flex items-center gap-1">
                <AlertCircle className="w-3 h-3" />
                비밀번호가 일치하지 않습니다
              </p>
            )}
          </div>

          {/* Submit Button */}
          <div className="pt-2">
            <button
              onClick={handleChangePassword}
              disabled={savingPassword || !passwordForm.current || !passwordForm.new || !passwordForm.confirm || passwordForm.new !== passwordForm.confirm}
              className={cn(
                "px-4 py-2 rounded-xl",
                "bg-accent text-background font-medium",
                "hover:bg-accent/90",
                "disabled:opacity-50 disabled:cursor-not-allowed",
                "transition-all duration-200",
                "flex items-center gap-2"
              )}
            >
              {savingPassword ? (
                <span className="w-4 h-4 border-2 border-background/30 border-t-background rounded-full animate-spin" />
              ) : (
                <Save className="w-4 h-4" />
              )}
              비밀번호 변경
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
