import React from 'react';
import { Icon } from './Icon';
import type { Language, Message, MessageStatus } from '../types';

const STATUS_LABELS: Record<Language, Partial<Record<MessageStatus, string>>> = {
  'ar-EG': {
    partial: 'إجابة جزئية — جاوبت الجزء المتاح فقط',
    clarification: 'محتاج توضيح',
    unsupported: 'مفيش معلومة موثقة كافية في سياسات الديمو',
    unavailable: 'الخدمة المحلية غير متاحة — شغّل FastAPI وOllama وجرّب تاني',
    error: 'تعذر إرسال السؤال — تقدر تجرب تاني',
  },
  'ar-MSA': {
    partial: 'إجابة جزئية — تمت الإجابة عن الجزء المتاح فقط',
    clarification: 'أحتاج توضيحاً',
    unsupported: 'لا توجد معلومات موثقة كافية في سياسات العرض التجريبي',
    unavailable: 'الخدمة المحلية غير متاحة — شغّل FastAPI وOllama ثم أعد المحاولة',
    error: 'تعذر إرسال السؤال — يمكنك المحاولة مرة أخرى',
  },
  en: {
    partial: 'Partial answer — only the covered part was answered',
    clarification: 'Clarification needed',
    unsupported: 'Not enough approved demo information',
    unavailable: 'Local service unavailable — start FastAPI and Ollama, then retry',
    error: 'Could not send the question — please try again',
  },
};

export const StatusBadge: React.FC<{ status?: MessageStatus; language?: Language; compact?: boolean }> = ({
  status, language = 'ar-EG', compact = false,
}) => {
  const label = status ? STATUS_LABELS[language][status] : undefined;
  if (!label) return null;
  const tone = status === 'error' || status === 'unavailable'
    ? 'bg-red-50 text-red-800 border-red-200'
    : status === 'partial' || status === 'clarification'
      ? 'bg-amber-50 text-amber-900 border-amber-200'
      : 'bg-orange-50 text-orange-900 border-orange-200';
  return (
    <p role="status" className={`${compact ? 'text-[11px]' : 'text-xs'} font-bold mb-2 rounded-lg border px-2.5 py-1.5 ${tone}`}>
      {label}
    </p>
  );
};

export const SourceList: React.FC<{ sources?: Message['sources']; language?: Language; compact?: boolean }> = ({
  sources, language = 'ar-EG', compact = false,
}) => {
  if (!sources?.length) return null;
  const title = language === 'en' ? 'Approved sources' : language === 'ar-MSA' ? 'المصادر المعتمدة' : 'المصادر المعتمدة';
  return (
    <details className={`mt-3 rounded-xl border border-gray-200 bg-gray-50 ${compact ? 'text-[11px]' : 'text-xs'}`}>
      <summary className="cursor-pointer select-none px-3 py-2 font-bold text-gray-700">
        {title} ({sources.length})
      </summary>
      <ul className="space-y-1 px-3 pb-3">
        {sources.map(source => {
          const section = typeof source.source.section === 'string' ? source.source.section : null;
          const kind = typeof source.source.evidence_type === 'string' ? source.source.evidence_type : null;
          return (
            <li key={source.id} className="break-words text-gray-600">
              <span className="font-mono" dir="ltr">{source.id}</span>
              {section && <span> · {section}</span>}
              {kind && <span className="text-gray-400"> · {kind}</span>}
            </li>
          );
        })}
      </ul>
    </details>
  );
};

export const TypingIndicator: React.FC<{ language?: Language; compact?: boolean }> = ({
  language = 'ar-EG', compact = false,
}) => (
  <div role="status" aria-label={language === 'en' ? 'Waiting for a reply' : 'جاري انتظار الرد'}
       className="flex w-full justify-end animate-fadeIn">
    {!compact && (
      <div className="w-8 h-8 ml-3 bg-gray-200 rounded-full flex items-center justify-center text-gray-500 self-end mb-1">
        <Icon name="robot" className="w-4 h-4" />
      </div>
    )}
    <div className={`bg-white border border-gray-200 rounded-2xl rounded-bl-none shadow-sm flex gap-1.5 ${compact ? 'p-3' : 'p-4'}`}>
      <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" />
      <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce animation-delay-100" />
      <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce animation-delay-200" />
    </div>
  </div>
);

export const ChatMessage: React.FC<{ message: Message; compact?: boolean }> = ({ message, compact = false }) => {
  const language = message.language ?? 'ar-EG';
  if (message.role === 'user') {
    return (
      <div className="flex w-full justify-start animate-fadeIn">
        <div className="max-w-[85%]" lang={language} dir={message.dir ?? 'rtl'}>
          <div className={`bg-[#FF5A00] text-white rounded-2xl rounded-br-none shadow-sm text-start whitespace-pre-wrap ${compact ? 'p-3 text-sm' : 'p-4 text-base leading-relaxed'}`}>
            {message.text}
          </div>
          <div className="text-[10px] text-gray-400 mt-1 px-1 text-end" dir="ltr">
            {message.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
          </div>
        </div>
      </div>
    );
  }
  return (
    <div className="flex w-full justify-end animate-fadeIn">
      {!compact && (
        <div className="w-8 h-8 ml-3 bg-gray-200 rounded-full flex items-center justify-center text-gray-500 self-end mb-1">
          <Icon name="robot" className="w-4 h-4" />
        </div>
      )}
      <div className="max-w-[85%]" lang={language} dir={message.dir ?? 'rtl'}>
        <div className={`bg-white text-gray-800 border border-gray-200 rounded-2xl rounded-bl-none shadow-sm text-start ${compact ? 'p-3 text-sm' : 'p-4 text-base leading-relaxed'}`}>
          <StatusBadge status={message.status} language={language} compact={compact} />
          <div className="whitespace-pre-wrap break-words">{message.text}</div>
          <SourceList sources={message.sources} language={language} compact={compact} />
        </div>
        <div className="text-[10px] text-gray-400 mt-1 px-1 text-end" dir="ltr">
          {message.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
        </div>
      </div>
    </div>
  );
};
