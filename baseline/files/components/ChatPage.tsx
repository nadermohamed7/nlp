import React, { useRef, useEffect } from 'react';
import type { Page } from '../types';
import { messageStatus, useTextChat } from '../hooks/useTextChat';
import { DEMO_COMPANY_NAME } from '../constants/demo';

interface ChatPageProps {
  onNavigate: (page: Page) => void;
}

export const ChatPage: React.FC<ChatPageProps> = ({ onNavigate }) => {
  const { messages, inputValue, setInputValue, isLoading, notice, handleSendMessage } = useTextChat();

  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  return (
    <section className="min-h-screen bg-gray-50 flex items-center justify-center p-4 md:p-8 relative overflow-hidden">
        {/* Background blobs similar to login */}
        <div className="absolute top-[-10%] left-[-5%] w-96 h-96 bg-blue-100 rounded-full mix-blend-multiply filter blur-3xl opacity-30 animate-blob"></div>
        <div className="absolute bottom-[-10%] right-[-5%] w-96 h-96 bg-orange-100 rounded-full mix-blend-multiply filter blur-3xl opacity-30 animate-blob animation-delay-2000"></div>

        <div className="w-full max-w-4xl bg-white rounded-3xl shadow-2xl overflow-hidden flex flex-col h-[85vh] border border-gray-100 relative z-10">
            
            {/* Header */}
            <div className="bg-gradient-to-r from-[#FF5A00] to-orange-500 p-6 flex items-center justify-between text-white shadow-lg">
                <div className="flex items-center gap-4">
                    <div className="w-14 h-14 bg-white/20 rounded-full flex items-center justify-center backdrop-blur-md border-2 border-white/30">
                        <i className="fa-solid fa-robot text-2xl"></i>
                    </div>
                    <div>
                        <h1 className="font-bold text-2xl">كريم · {DEMO_COMPANY_NAME}</h1>
                        <p className="text-orange-100 text-sm flex items-center gap-2">
                            <span className="w-2 h-2 bg-orange-100 rounded-full"></span>
                            مساعد سياسات تجريبي محلي
                        </p>
                    </div>
                </div>
                
                <button 
                    onClick={() => onNavigate('home')}
                    className="w-10 h-10 bg-white/10 hover:bg-white/20 rounded-full flex items-center justify-center transition-colors backdrop-blur-sm"
                    title="العودة للرئيسية"
                >
                    <i className="fa-solid fa-arrow-left text-lg"></i>
                </button>
            </div>

            <p role="note" className="shrink-0 px-6 py-3 text-sm leading-relaxed text-orange-900 bg-orange-50 border-b border-orange-100">{notice}</p>

            {/* Chat Body */}
            <div role="log" aria-label="رسائل الشات" aria-live="polite" aria-busy={isLoading} className="flex-1 min-h-0 overflow-y-auto p-6 space-y-6 bg-[#f8f9fa] bg-[url('https://www.transparenttextures.com/patterns/subtle-white-feathers.png')]">
                 {messages.map((msg, idx) => (
                    <div 
                        key={idx} 
                        className={`flex w-full ${msg.role === 'user' ? 'justify-start' : 'justify-end'} animate-fadeIn`}
                    >
                         {msg.role === 'model' && (
                            <div className="w-8 h-8 ml-3 bg-gray-200 rounded-full flex items-center justify-center text-gray-500 self-end mb-1">
                                <i className="fa-solid fa-robot text-sm"></i>
                            </div>
                        )}
                        
                        <div className="max-w-[75%]">
                            <div 
                                className={`p-4 rounded-2xl text-base leading-relaxed shadow-sm relative ${
                                    msg.role === 'user' 
                                    ? 'bg-gradient-to-tr from-[#FF5A00] to-orange-400 text-white rounded-br-none' 
                                    : 'bg-white text-gray-800 border border-gray-200 rounded-bl-none'
                                }`}
                            >
                                {messageStatus(msg.status) && <p className="font-bold text-orange-900 mb-2">{messageStatus(msg.status)}</p>}
                                <p className="whitespace-pre-wrap">{msg.text}</p>

                            </div>
                             <div className={`text-xs text-gray-400 mt-1 px-1 ${msg.role === 'user' ? 'text-right' : 'text-left'}`}>
                                {msg.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                            </div>
                        </div>
                    </div>
                ))}
                
                {isLoading && (
                     <div role="status" aria-label="جاري انتظار الرد" className="flex w-full justify-end">
                        <div className="w-8 h-8 ml-3 bg-gray-200 rounded-full flex items-center justify-center text-gray-500 self-end mb-1">
                                <i className="fa-solid fa-robot text-sm"></i>
                        </div>
                        <div className="bg-white p-4 rounded-2xl rounded-bl-none border border-gray-200 shadow-sm">
                            <div className="flex gap-1.5">
                                <span className="w-2.5 h-2.5 bg-gray-400 rounded-full animate-bounce"></span>
                                <span className="w-2.5 h-2.5 bg-gray-400 rounded-full animate-bounce animation-delay-100"></span>
                                <span className="w-2.5 h-2.5 bg-gray-400 rounded-full animate-bounce animation-delay-200"></span>
                            </div>
                        </div>
                    </div>
                )}
                <div ref={messagesEndRef} />
            </div>

            {/* Input Footer */}
            <div className="p-4 bg-white border-t border-gray-200">
                <form onSubmit={handleSendMessage} className="relative flex items-center gap-3 bg-gray-50 p-2 rounded-2xl border border-gray-200 focus-within:border-orange-300 focus-within:ring-4 focus-within:ring-orange-100 transition-all">
                    <input
                        type="text"
                        value={inputValue}
                        onChange={(e) => setInputValue(e.target.value)}
                        placeholder="اكتب رسالتك هنا..."
                        aria-label="سؤالك عن سياسات الديمو"
                        maxLength={2000}
                        className="flex-1 bg-transparent border-none focus:ring-0 text-gray-700 placeholder-gray-400 h-10 px-2"
                        disabled={isLoading}
                        autoFocus
                    />
                    
                    <button 
                        aria-label="إرسال السؤال"
                        type="submit" 
                        disabled={!inputValue.trim() || isLoading}
                        className="w-12 h-10 bg-[#FF5A00] text-white rounded-xl flex items-center justify-center shadow-md shadow-orange-500/20 hover:bg-orange-600 hover:scale-105 active:scale-95 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                        <i className="fa-solid fa-paper-plane rtl:rotate-180"></i>
                    </button>
                </form>
                <div className="text-center mt-2">
                     <p className="text-[10px] text-gray-400">لقمة ديمو · رد كامل من الخدمة المحلية</p>
                </div>
            </div>
        </div>
    </section>
  );
};
