export const CHAT_API_URL = 'http://127.0.0.1:8000/api/chat';

export interface ChatSource {
  id: string;
  source: Record<string, unknown>;
}

export interface ChatReply {
  answer: string;
  abstained: boolean;
  reason: string;
  sources: ChatSource[];
  retrieved_ids: string[];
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

const record = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);
const text = (value: unknown): value is string => typeof value === 'string' && value.trim().length > 0;

export function isChatReply(value: unknown): value is ChatReply {
  if (!record(value) || !text(value.answer) || typeof value.abstained !== 'boolean' || !text(value.reason)
      || !text(value.company_name) || !text(value.notice) || value.mock !== true || value.data_kind !== 'fictional_demo'
      || !value.answer.includes(value.notice) || !Array.isArray(value.sources) || !Array.isArray(value.retrieved_ids)) return false;
  const sources = value.sources;
  const ids = value.retrieved_ids;
  if (value.abstained ? ids.length !== 0 : ids.length === 0) return false;
  return sources.every(s => record(s) && text(s.id) && record(s.source))
    && ids.every(id => text(id) && sources.some(s => s.id === id));
}

export async function sendChatQuestion(question: string, options: { signal?: AbortSignal; timeoutMs?: number } = {}): Promise<ChatReply> {
  if (!question.trim() || [...question].length > 2000) throw new ChatApiError('validation', 422);
  const controller = new AbortController();
  const abort = () => controller.abort();
  options.signal?.addEventListener('abort', abort, { once: true });
  if (options.signal?.aborted) controller.abort();
  const timer = setTimeout(abort, options.timeoutMs ?? 180_000);
  try {
    const response = await fetch(CHAT_API_URL, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question }), signal: controller.signal,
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

export function chatErrorMessage(error: unknown): string {
  const kind = error instanceof ChatApiError ? error.kind : 'network';
  if (kind === 'validation') return 'اكتب سؤال من 1 لـ2000 حرف، مش مسافات بس، وجرب تاني.';
  if (kind === 'timeout') return 'الرد اتأخر. اتأكد إن FastAPI وOllama شغالين محلياً وجرب تاني.';
  if (kind === 'invalid_response') return 'الخدمة المحلية رجعت رد غير متوقع. جرّب تاني أو راجع تشغيل الـAPI.';
  if (kind === 'server') return 'حصل خطأ في الخدمة المحلية. جرّب تاني بعد شوية.';
  return 'مش قادر أوصل للخدمة المحلية. اتأكد إن FastAPI شغال على 127.0.0.1:8000 وإن Ollama شغال، وجرب تاني.';
}
