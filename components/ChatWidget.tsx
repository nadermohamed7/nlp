import React, { useEffect, useRef } from 'react';
import { useTextChat } from '../hooks/useTextChat';
import { ChatHeader } from './ChatHeader';
import { ChatMessage, TypingIndicator } from './ChatMessage';
import { ChatComposer } from './ChatComposer';
import { Icon } from './Icon';
import { COMPANY_NAME } from '../constants/demo';

export const ChatWidget: React.FC<{ isOpen: boolean; setIsOpen: (value: boolean) => void }> = ({ isOpen, setIsOpen }) => {
  const {
    messages, inputValue, setInputValue, isLoading, notice, noticeLanguage,
    replyLanguage, setReplyLanguage, handleSendMessage, resetConversation,
  } = useTextChat();
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const log = messagesEndRef.current?.parentElement;
    log?.scrollTo({ top: log.scrollHeight, behavior: 'smooth' });
  }, [messages, isOpen, isLoading]);

  return (
    <>
      {!isOpen && (
        <button
          aria-label={`افتح شات ${COMPANY_NAME}`}
          onClick={() => setIsOpen(true)}
          className="fixed bottom-6 right-6 w-16 h-16 bg-[#FF5A00] text-white rounded-full shadow-2xl shadow-orange-500/50 flex items-center justify-center cursor-pointer hover:scale-110 transition-transform duration-300 z-50 group"
        >
          <span className="absolute w-full h-full bg-[#FF5A00] rounded-full animate-ping opacity-20" />
          <Icon name="robot" className="w-7 h-7 group-hover:rotate-12 transition-transform" />
        </button>
      )}

      <div className={`fixed inset-0 z-50 flex items-end sm:items-center justify-center sm:justify-end sm:px-6 pointer-events-none ${isOpen ? 'opacity-100' : 'opacity-0 transition-opacity duration-300'}`}>
        <div
          className={`absolute inset-0 bg-black/40 sm:bg-transparent transition-opacity duration-300 pointer-events-auto ${isOpen ? 'block sm:hidden' : 'hidden'}`}
          onClick={() => setIsOpen(false)}
        />

        <div
          role="dialog" aria-label={`شات ${COMPANY_NAME}`} aria-hidden={!isOpen} inert={!isOpen}
          className={`bg-white w-full sm:w-[420px] h-[80vh] sm:h-[640px] rounded-t-3xl sm:rounded-3xl shadow-2xl flex flex-col pointer-events-auto transform transition-transform duration-300 border border-gray-100 ${isOpen ? 'translate-y-0' : 'translate-y-[110%]'}`}
        >
          <ChatHeader
            onReset={resetConversation}
            onClose={() => setIsOpen(false)}
            closeLabel="إغلاق الشات"
            icon="xmark"
            subtitle="مساعد السياسات"
            rounded="top-3xl"
          />

          <p role="note" lang={noticeLanguage} dir={noticeLanguage === 'en' ? 'ltr' : 'rtl'}
             className="shrink-0 text-start px-4 py-2 text-sm leading-relaxed text-orange-900 bg-orange-50 border-b border-orange-100">
            {notice}
          </p>

          <div role="log" aria-label="رسائل الشات" aria-live="polite" aria-busy={isLoading}
               className="flex-1 min-h-0 overflow-y-auto p-4 space-y-4 bg-gray-50 scroll-smooth">
            {messages.map((message, index) => <ChatMessage key={index} message={message} compact />)}
            {isLoading && <TypingIndicator compact />}
            <div ref={messagesEndRef} />
          </div>

          <div className="p-4 bg-white border-t border-gray-100 rounded-b-3xl">
            <ChatComposer
              compact
              inputValue={inputValue}
              setInputValue={setInputValue}
              handleSendMessage={handleSendMessage}
              isLoading={isLoading}
              replyLanguage={replyLanguage}
              setReplyLanguage={setReplyLanguage}
            />
          </div>
        </div>
      </div>
    </>
  );
};
