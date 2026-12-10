import React, { useEffect, useRef } from 'react';
import type { Page } from '../types';
import { useTextChat } from '../hooks/useTextChat';
import { ChatHeader } from './ChatHeader';
import { ChatMessage, TypingIndicator } from './ChatMessage';
import { ChatComposer } from './ChatComposer';

interface ChatPageProps {
  onNavigate: (page: Page) => void;
}

export const ChatPage: React.FC<ChatPageProps> = ({ onNavigate }) => {
  const {
    messages, inputValue, setInputValue, isLoading, notice, noticeLanguage,
    replyLanguage, setReplyLanguage, handleSendMessage, resetConversation,
  } = useTextChat();
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const log = messagesEndRef.current?.parentElement;
    log?.scrollTo({ top: log.scrollHeight, behavior: 'smooth' });
  }, [messages, isLoading]);

  return (
    <section className="min-h-screen bg-gray-50 flex items-center justify-center p-4 md:p-8 relative overflow-hidden">
      <div className="absolute top-[-10%] left-[-5%] w-96 h-96 bg-blue-100 rounded-full mix-blend-multiply filter blur-3xl opacity-30 animate-blob" />
      <div className="absolute bottom-[-10%] right-[-5%] w-96 h-96 bg-orange-100 rounded-full mix-blend-multiply filter blur-3xl opacity-30 animate-blob animation-delay-2000" />

      <div className="w-full max-w-4xl bg-white rounded-3xl shadow-2xl overflow-hidden flex flex-col h-[85vh] border border-gray-100 relative z-10">
        <ChatHeader onReset={resetConversation} onClose={() => onNavigate('home')} closeLabel="العودة للرئيسية" icon="arrow-left" subtitle="مساعد سياسات تجريبي محلي" />

        <p role="note" lang={noticeLanguage} dir={noticeLanguage === 'en' ? 'ltr' : 'rtl'} className="shrink-0 text-start px-6 py-3 text-sm leading-relaxed text-orange-900 bg-orange-50 border-b border-orange-100">
          {notice}
        </p>

        <div role="log" aria-label="رسائل الشات" aria-live="polite" aria-busy={isLoading}
             className="flex-1 min-h-0 overflow-y-auto p-6 space-y-6 bg-[#f8f9fa] scroll-smooth">
          {messages.map((message, index) => <ChatMessage key={index} message={message} />)}
          {isLoading && <TypingIndicator />}
          <div ref={messagesEndRef} />
        </div>

        <ChatComposer
          inputValue={inputValue}
          setInputValue={setInputValue}
          handleSendMessage={handleSendMessage}
          isLoading={isLoading}
          replyLanguage={replyLanguage}
          setReplyLanguage={setReplyLanguage}
        />
        <p className="pb-3 text-center text-[10px] text-gray-400">
          ديمو محلي · إجابات من الحقائق والسياسات المعتمدة فقط
        </p>
      </div>
    </section>
  );
};
