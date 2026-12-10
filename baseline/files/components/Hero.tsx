import React from 'react';
import { Page } from '../types';

interface HeroProps {
  onStartChat: () => void;
  onNavigate: (page: Page) => void;
}

export const Hero: React.FC<HeroProps> = ({ onStartChat, onNavigate }) => {
  return (
    <section className="relative pt-32 pb-20 overflow-hidden bg-gradient-to-b from-orange-50 to-white">
      <div className="container mx-auto px-6">
        <div className="flex flex-col lg:flex-row items-center gap-12">
          
          {/* Text Content */}
          <div className="flex-1 text-center lg:text-right z-10">
            <div className="inline-block bg-[#FF5A00]/10 text-[#FF5A00] px-4 py-1 rounded-full text-sm font-bold mb-6 animate-pulse">
              مشروع أكاديمي · لقمة ديمو
            </div>
            <h1 className="text-4xl md:text-6xl font-extrabold text-gray-900 leading-tight mb-6">
              اسأل عن سياسات الديمو.. <br />
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-[#FF5A00] to-orange-400">
                بين إيديك
              </span>
            </h1>
            <p className="text-xl text-gray-600 mb-8 leading-relaxed max-w-2xl mx-auto lg:mx-0">
              "كريم" مساعد لقمة ديمو لشرح السياسات الوهمية بالمصري.
              تجربة محلية للتعلّم؛ مفيش متابعة أوردرات فعلية أو استرداد فلوس أو تواصل مع دعم حقيقي.
            </p>
            
            <div className="flex flex-col sm:flex-row gap-4 justify-center lg:justify-start">
              <button 
                onClick={onStartChat}
                className="bg-[#FF5A00] text-white px-8 py-4 rounded-xl font-bold text-lg shadow-xl shadow-orange-500/30 hover:bg-orange-600 hover:scale-105 transition-all duration-300 flex items-center justify-center gap-3"
              >
                <i className="fa-solid fa-comments"></i>
                جرب كريم الآن
              </button>
              <button 
                onClick={() => onNavigate('chat')}
                className="bg-white text-gray-700 border-2 border-gray-200 px-8 py-4 rounded-xl font-bold text-lg hover:border-[#FF5A00] hover:text-[#FF5A00] transition-all duration-300 flex items-center justify-center gap-3"
              >
                <i className="fa-solid fa-robot"></i>
                تحدث إلي كريم
              </button>
            </div>
          </div>

          {/* Visual Content */}
          <div className="flex-1 w-full max-w-lg relative">
            <div className="absolute top-0 right-0 w-72 h-72 bg-orange-300 rounded-full mix-blend-multiply filter blur-3xl opacity-20 animate-blob"></div>
            <div className="absolute -bottom-8 left-0 w-72 h-72 bg-purple-300 rounded-full mix-blend-multiply filter blur-3xl opacity-20 animate-blob animation-delay-2000"></div>
            
            <div className="relative z-10 transform hover:scale-105 transition-transform duration-500">
                <img 
                    src="https://images.unsplash.com/photo-1556745757-8d76bdb6984b?q=80&w=800&auto=format&fit=crop" 
                    alt="Customer Support Agent" 
                    className="rounded-3xl shadow-2xl border-4 border-white object-cover h-[400px] w-full"
                />
                {/* Floating Badge */}
                <div className="absolute -bottom-6 -right-6 bg-white p-4 rounded-2xl shadow-xl flex items-center gap-4 animate-bounce">
                    <div className="w-12 h-12 bg-green-100 rounded-full flex items-center justify-center text-green-600 text-xl">
                        <i className="fa-solid fa-check"></i>
                    </div>
                    <div>
                        <p className="text-xs text-gray-500 font-bold">نوع التجربة</p>
                        <p className="text-xl font-bold text-gray-800">ديمو محلي</p>
                    </div>
                </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};
