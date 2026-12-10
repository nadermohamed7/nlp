import React, { useRef, useEffect } from 'react';
import { messageStatus, useTextChat } from '../hooks/useTextChat';
import { DEMO_COMPANY_NAME } from '../constants/demo';

export const ChatWidget: React.FC<{ isOpen: boolean; setIsOpen: (val: boolean) => void }> = ({ isOpen, setIsOpen }) => {
  const { messages, inputValue, setInputValue, isLoading, notice, handleSendMessage } = useTextChat();

  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isOpen, isLoading]);

  return (
    <>
      {/* Floating Action Button */}
      {!isOpen && (
        <button
          aria-label="افتح شات لقمة ديمو"
          onClick={() => setIsOpen(true)}
          className="fixed bottom-6 right-6 w-16 h-16 bg-[#FF5A00] text-white rounded-full shadow-2xl shadow-orange-500/50 flex items-center justify-center text-3xl cursor-pointer hover:scale-110 transition-transform duration-300 z-50 group"
        >
          <span className="absolute w-full h-full bg-[#FF5A00] rounded-full animate-ping opacity-20"></span>
          <i className="fa-solid fa-robot group-hover:rotate-12 transition-transform"></i>
        </button>
      )}

      {/* Chat Window Overlay */}
      <div 
        className={`fixed inset-0 z-50 flex items-end sm:items-center justify-center sm:justify-end sm:px-6 pointer-events-none ${isOpen ? 'opacity-100' : 'opacity-0 transition-opacity duration-300'}`}
      >
        {/* Backdrop on mobile */}
        <div 
            className={`absolute inset-0 bg-black/40 sm:bg-transparent transition-opacity duration-300 pointer-events-auto ${isOpen ? 'block sm:hidden' : 'hidden'}`}
            onClick={() => setIsOpen(false)}
        ></div>

        {/* The Window */}
        <div 
          role="dialog" aria-label="شات لقمة ديمو" aria-hidden={!isOpen} inert={!isOpen}
          className={`bg-white w-full sm:w-[400px] h-[80vh] sm:h-[600px] rounded-t-3xl sm:rounded-3xl shadow-2xl flex flex-col pointer-events-auto transform transition-transform duration-300 border border-gray-100 ${isOpen ? 'translate-y-0' : 'translate-y-[110%]'}`}
        >
          
          {/* Header */}
          <div className="bg-[#FF5A00] p-4 rounded-t-3xl flex items-center justify-between text-white shadow-md z-10">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-white/20 rounded-full flex items-center justify-center backdrop-blur-sm">
                <i className="fa-solid fa-robot text-xl"></i>
              </div>
              <div>
                <h3 className="font-bold text-lg leading-none">كريم · {DEMO_COMPANY_NAME}</h3>
                <span className="text-xs text-orange-100 flex items-center gap-1">
                  <span className="w-2 h-2 bg-orange-100 rounded-full"></span>
                  شات تجريبي محلي
                </span>
              </div>
            </div>
            <button 
              aria-label="إغلاق الشات"
              onClick={() => setIsOpen(false)} 
              className="w-8 h-8 flex items-center justify-center hover:bg-white/20 rounded-full transition-colors"
            >
              <i className="fa-solid fa-xmark text-lg"></i>
            </button>
          </div>

          <p role="note" className="shrink-0 px-4 py-2 text-xs leading-relaxed text-orange-900 bg-orange-50 border-b border-orange-100">{notice}</p>

          {/* Messages Area */}
          <div role="log" aria-label="رسائل الشات" aria-live="polite" aria-busy={isLoading} className="flex-1 min-h-0 overflow-y-auto p-4 space-y-4 bg-gray-50 scroll-smooth">
            {messages.map((msg, idx) => (
              <div 
                key={idx} 
                className={`flex w-full ${msg.role === 'user' ? 'justify-start' : 'justify-end'}`}
              >
                <div 
                  className={`max-w-[85%] p-3 rounded-2xl text-sm leading-relaxed shadow-sm ${
                    msg.role === 'user' 
                      ? 'bg-[#FF5A00] text-white rounded-br-none' 
                      : 'bg-white text-gray-800 border border-gray-100 rounded-bl-none'
                  }`}
                >
                  {messageStatus(msg.status) && <p className="font-bold text-orange-900 mb-2">{messageStatus(msg.status)}</p>}
                  <p className="whitespace-pre-wrap">{msg.text}</p>

                </div>
              </div>
            ))}
            {isLoading && (
              <div role="status" aria-label="جاري انتظار الرد" className="flex justify-end w-full">
                <div className="bg-white p-3 rounded-2xl rounded-bl-none border border-gray-100 shadow-sm flex gap-1">
                  <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce"></span>
                  <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce animation-delay-100"></span>
                  <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce animation-delay-200"></span>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Input Area */}
          <div className="p-4 bg-white border-t border-gray-100 rounded-b-3xl">
            <form onSubmit={handleSendMessage} className="relative flex items-center gap-2">
              
              <input
                type="text"
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                placeholder="اكتب رسالتك هنا..."
                aria-label="سؤالك عن سياسات الديمو"
                maxLength={2000}
                className="flex-1 bg-gray-100 text-gray-800 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-[#FF5A00]/50 transition-all placeholder-gray-400"
                disabled={isLoading}
              />
              <button 
                aria-label="إرسال السؤال"
                type="submit" 
                disabled={!inputValue.trim() || isLoading}
                className="bg-[#FF5A00] text-white w-10 h-10 rounded-xl flex items-center justify-center shadow-lg shadow-orange-500/30 hover:bg-orange-600 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
              >
                <i className="fa-solid fa-paper-plane rtl:rotate-180"></i>
              </button>
            </form>
          </div>

        </div>
      </div>
    </>
  );
};
