/**
 * Centralized logging utility for consistent error handling
 */

type LogLevel = 'debug' | 'info' | 'warn' | 'error';

interface LogEntry {
  level: LogLevel;
  message: string;
  context?: string;
  data?: unknown;
  timestamp: string;
}

const isDevelopment = process.env.NODE_ENV === 'development';

function formatLogEntry(entry: LogEntry): string {
  const prefix = entry.context ? `[${entry.context}]` : '';
  return `${entry.timestamp} ${entry.level.toUpperCase()} ${prefix} ${entry.message}`;
}

function createLogEntry(level: LogLevel, message: string, context?: string, data?: unknown): LogEntry {
  return {
    level,
    message,
    context,
    data,
    timestamp: new Date().toISOString(),
  };
}

export const logger = {
  debug(message: string, context?: string, data?: unknown) {
    if (!isDevelopment) return;
    const entry = createLogEntry('debug', message, context, data);
    console.debug(formatLogEntry(entry), data ?? '');
  },

  info(message: string, context?: string, data?: unknown) {
    const entry = createLogEntry('info', message, context, data);
    console.info(formatLogEntry(entry), data ?? '');
  },

  warn(message: string, context?: string, data?: unknown) {
    const entry = createLogEntry('warn', message, context, data);
    console.warn(formatLogEntry(entry), data ?? '');
  },

  error(message: string, context?: string, error?: unknown) {
    const entry = createLogEntry('error', message, context, error);
    console.error(formatLogEntry(entry), error ?? '');

    // In production, you could send errors to a monitoring service here
    // Example: sendToErrorTracking(entry);
  },
};

export default logger;
