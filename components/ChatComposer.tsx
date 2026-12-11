import React from 'react';
import type { FormEvent } from 'react';
import { Icon } from './Icon';
import type { ReplyLanguage } from '../types';

const LABELS: Record<ReplyLanguage, string> = {
  auto: 'تلقائي',
  'ar-EG': 'مصري',
  'ar-MSA': 'فصحى',
  en: 'English',
};

export const ChatComposer: React.FC<{
  inputValue: string;
  setInputValue: (value: string) => void;
  handleSendMessage: (event?: FormEvent) => void;
  isLoading: boolean;
  replyLanguage: ReplyLanguage;
  setReplyLanguage: (value: ReplyLanguage) => void;
  compact?: boolean;
}> = ({ inputValue, setInputValue, handleSendMessage, isLoading, replyLanguage, setReplyLanguage, compact = false }) => {
  const textDir = replyLanguage === 'en' ? 'ltr' : replyLanguage === 'auto' ? 'auto' : 'rtl';
  return (
    <div className={compact ? '' : 'p-4 bg-white border-t border-gray-200'}>
      <div className="mb-2 flex items-center justify-between gap-3 text-xs text-gray-500">
        <label className="flex items-center gap-2 font-bold">
          <Icon name="globe" className="w-4 h-4" />
          <span>لغة الرد</span>
          <select
            value={replyLanguage}
            onChange={event => setReplyLanguage(event.target.value as ReplyLanguage)}
            aria-label="لغة الرد"
            className="rounded-lg border border-gray-200 bg-white px-2 py-1 font-bold text-gray-700 focus:outline-none focus:ring-2 focus:ring-[#FF5A00]/40"
          >
            {(Object.keys(LABELS) as ReplyLanguage[]).map(value => (
              <option key={value} value={value}>{LABELS[value]}</option>
            ))}
          </select>
        </label>
        <span className="hidden sm:inline text-gray-400">تلقائي = حسب لغة السؤال</span>
      </div>
      <form onSubmit={handleSendMessage}
            className={`relative flex items-center gap-3 rounded-2xl border border-gray-200 bg-gray-50 focus-within:border-orange-300 focus-within:ring-4 focus-within:ring-orange-100 transition-all ${compact ? 'p-2' : 'p-2'}`}>
        <input
          type="text"
          value={inputValue}
          onChange={event => setInputValue(event.target.value)}
          placeholder={replyLanguage === 'en' ? 'Type your question…' : 'اكتب رسالتك هنا...'}
          aria-label="سؤالك عن سياسات الخدمة"
          maxLength={2000}
          dir={textDir}
          className="flex-1 bg-transparent border-none focus:ring-0 text-gray-700 placeholder-gray-400 h-10 px-2 text-start"
          disabled={isLoading}
          autoFocus={!compact}
        />
        <button
          aria-label="إرسال السؤال"
          type="submit"
          disabled={!inputValue.trim() || isLoading}
          className="w-12 h-10 bg-[#FF5A00] text-white rounded-xl flex items-center justify-center shadow-md shadow-orange-500/20 hover:bg-orange-600 hover:scale-105 active:scale-95 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <Icon name="paper-plane" className="w-5 h-5 rtl-flip" />
        </button>
      </form>
    </div>
  );
};
