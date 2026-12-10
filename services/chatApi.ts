import type { Direction, Language, ReplyLanguage } from '../types';

export const CHAT_API_URL = 'http://127.0.0.1:8000/api/chat';

export interface ChatSource {
  id: string;
  source: Record<string, unknown>;
}

export interface ChatContextTurn {
  policy_ids: string[];
  fact_ids: string[];
}

export type ChatReplyStatus = 'smalltalk' | 'answered' | 'partial' | 'clarification' | 'unsupported' | 'unavailable';

export interface ChatReply {
  answer: string;
  abstained: boolean;
  reason: string;
  sources: ChatSource[];
  retrieved_ids: string[];
  fact_ids: string[];
  status: ChatReplyStatus;
  partial: boolean;
  missing: string[];
  language: Language;
  detected_language: string;
  dir: Direction;
  mock: true;
  data_kind: 'fictional_demo';
  company_name: string;
  notice: string;
}

type ErrorKind = 'network' | 'timeout' | 'validation' | 'server' | 'invalid_response';

export class ChatApiError extends Error {
  kind: ErrorKind;
  status?: number;
  constructor(kind: ErrorKind, status?: number) {
    super(kind);
    this.name = 'ChatApiError';
    this.kind = kind;
    this.status = status;
  }
}

const LANGUAGES: Language[] = ['ar-EG', 'ar-MSA', 'en'];
const STATUSES: ChatReplyStatus[] = ['smalltalk', 'answered', 'partial', 'clarification', 'unsupported', 'unavailable'];
const record = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);
const text = (value: unknown): value is string => typeof value === 'string' && value.trim().length > 0;

export function isChatReply(value: unknown): value is ChatReply {
  if (!record(value) || !text(value.answer) || typeof value.abstained !== 'boolean' || !text(value.reason)
      || !text(value.company_name) || !text(value.notice) || value.mock !== true
      || value.data_kind !== 'fictional_demo' || !value.answer.includes(value.notice)
      || !Array.isArray(value.sources) || !Array.isArray(value.retrieved_ids)
      || !Array.isArray(value.fact_ids) || !Array.isArray(value.missing)
      || typeof value.partial !== 'boolean' || typeof value.detected_language !== 'string'
      || !LANGUAGES.includes(value.language as Language) || !STATUSES.includes(value.status as ChatReplyStatus)
      || (value.dir !== 'rtl' && value.dir !== 'ltr')) return false;
  if (value.dir !== (value.language === 'en' ? 'ltr' : 'rtl')) return false;
  const sources = value.sources;
  const ids = value.retrieved_ids;
  if (!value.missing.every(item => typeof item === 'string' && item.trim().length > 0)) return false;
  if (!value.fact_ids.every(text)) return false;
  const answered = value.status === 'answered' || value.status === 'partial';
  if (answered) {
    if (value.abstained || ids.length === 0 || sources.length === 0) return false;
  } else if (value.status === 'smalltalk') {
    if (value.abstained || ids.length || sources.length || value.fact_ids.length || value.missing.length) return false;
  } else if (!value.abstained || ids.length !== 0 || sources.length !== 0 || value.fact_ids.length !== 0) {
    return false;
  }
  if (value.partial !== (value.status === 'partial')) return false;
  return sources.every(s => record(s) && text(s.id) && record(s.source))
    && ids.every(id => text(id) && sources.some(s => s.id === id));
}

// Used only for client-side errors before the API answers. The server owns real
// detection; this mirrors the documented priority closely enough for error text.
export function guessLanguage(question: string): Language {
  const arabic = /[\u0600-\u06FF]/.test(question);
  if (!arabic && /[A-Za-z]/.test(question)) return 'en';
  if (!arabic) return 'ar-EG';
  const msa = question.match(/هل\s|كيف\s|متى\s|أين\s|ما هي|ما هو|يرجى|أرغب|أود|يمكنني|هذه|هذا|التي|الذي|بشأن|وفقاً|بالإضافة|ينبغي/g);
  return (msa?.length ?? 0) >= 1 ? 'ar-MSA' : 'ar-EG';
}

export async function sendChatQuestion(
  question: string,
  options: { replyLanguage?: ReplyLanguage; signal?: AbortSignal; timeoutMs?: number; context?: ChatContextTurn[] } = {},
): Promise<ChatReply> {
  if (!question.trim() || [...question].length > 2000) throw new ChatApiError('validation', 422);
  const controller = new AbortController();
  const abort = () => controller.abort();
  options.signal?.addEventListener('abort', abort, { once: true });
  if (options.signal?.aborted) controller.abort();
  const timer = setTimeout(abort, options.timeoutMs ?? 180_000);
  try {
    const response = await fetch(CHAT_API_URL, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, reply_language: options.replyLanguage ?? 'auto', ...(options.context?.length ? { context: options.context } : {}) }),
      signal: controller.signal,
    });
    if (!response.ok) throw new ChatApiError(response.status === 422 ? 'validation' : 'server', response.status);
    let body: unknown;
    try { body = await response.json(); } catch { throw new ChatApiError('invalid_response'); }
    if (!isChatReply(body)) throw new ChatApiError('invalid_response');
    return body;
  } catch (error) {
    if (error instanceof ChatApiError) throw error;
    throw new ChatApiError(controller.signal.aborted ? 'timeout' : 'network');
  } finally {
    clearTimeout(timer);
    options.signal?.removeEventListener('abort', abort);
  }
}

const ERRORS: Record<Language, Record<ErrorKind, string>> = {
  'ar-EG': {
    validation: 'اكتب سؤال من 1 لـ2000 حرف، مش مسافات بس، وجرب تاني.',
    timeout: 'الرد اتأخر. اتأكد إن FastAPI وOllama شغالين محلياً وجرب تاني.',
    invalid_response: 'الخدمة المحلية رجعت رد غير متوقع. جرّب تاني أو راجع تشغيل الـAPI.',
    server: 'حصل خطأ في الخدمة المحلية. جرّب تاني بعد شوية.',
    network: 'مش قادر أوصل للخدمة المحلية. اتأكد إن FastAPI شغال على 127.0.0.1:8000 وإن Ollama شغال، وجرب تاني.',
  },
  'ar-MSA': {
    validation: 'اكتب سؤالاً من 1 إلى 2000 حرف، وليس مسافات فقط، ثم أعد المحاولة.',
    timeout: 'تأخر الرد. تأكد من تشغيل FastAPI وOllama محلياً ثم أعد المحاولة.',
    invalid_response: 'أعادت الخدمة المحلية رداً غير متوقع. أعد المحاولة أو راجع تشغيل الـAPI.',
    server: 'حدث خطأ في الخدمة المحلية. أعد المحاولة بعد قليل.',
    network: 'لا أستطيع الوصول إلى الخدمة المحلية. تأكد من تشغيل FastAPI على 127.0.0.1:8000 وOllama ثم أعد المحاولة.',
  },
  en: {
    validation: 'Write a question of 1–2000 characters that is not only whitespace, then try again.',
    timeout: 'The reply took too long. Make sure FastAPI and Ollama are running locally, then try again.',
    invalid_response: 'The local service returned an unexpected response. Try again or check the API.',
    server: 'The local service returned an error. Try again in a moment.',
    network: 'I cannot reach the local service. Make sure FastAPI is running on 127.0.0.1:8000 and Ollama is running, then try again.',
  },
};

export function chatErrorMessage(error: unknown, language: Language = 'ar-EG'): string {
  const kind = error instanceof ChatApiError ? error.kind : 'network';
  return ERRORS[language][kind];
}
