import React from 'react';
import { Page } from '../types';
import { DEMO_COMPANY_NAME } from '../constants/demo';
import { Icon } from './Icon';

interface HeroProps {
  onStartChat: () => void;
  onNavigate: (page: Page) => void;
}

export const Hero: React.FC<HeroProps> = ({ onStartChat, onNavigate }) => {
  return (
    <section className="relative pt-32 pb-20 overflow-hidden bg-gradient-to-b from-orange-50 to-white">
      <div className="container mx-auto px-6">
        <div className="flex flex-col lg:flex-row items-center gap-12">
          <div className="flex-1 text-center lg:text-right z-10">
            <div className="inline-block bg-[#FF5A00]/10 text-[#FF5A00] px-4 py-1 rounded-full text-sm font-bold mb-6">
              مشروع أكاديمي · <span dir="ltr">{DEMO_COMPANY_NAME}</span>
            </div>
            <h1 className="text-4xl md:text-6xl font-extrabold text-gray-900 leading-tight mb-6">
              اسأل عن سياسات الديمو.. <br />
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-[#FF5A00] to-orange-400">
                بين إيديك
              </span>
            </h1>
            <p className="text-xl text-gray-600 mb-8 leading-relaxed max-w-2xl mx-auto lg:mx-0">
              «كريم» مساعد <span dir="ltr">{DEMO_COMPANY_NAME}</span> لشرح السياسات الوهمية بالمصري والفصحى والإنجليزي.
              تجربة محلية للتعلّم؛ مفيش متابعة أوردرات فعلية أو استرداد فلوس أو تواصل مع دعم حقيقي.
            </p>

            <div className="flex flex-col sm:flex-row gap-4 justify-center lg:justify-start">
              <button
                onClick={onStartChat}
                className="bg-[#FF5A00] text-white px-8 py-4 rounded-xl font-bold text-lg shadow-xl shadow-orange-500/30 hover:bg-orange-600 hover:scale-105 transition-all duration-300 flex items-center justify-center gap-3"
              >
                <Icon name="comments" className="w-5 h-5" />
                جرب كريم الآن
              </button>
              <button
                onClick={() => onNavigate('chat')}
                className="bg-white text-gray-700 border-2 border-gray-200 px-8 py-4 rounded-xl font-bold text-lg hover:border-[#FF5A00] hover:text-[#FF5A00] transition-all duration-300 flex items-center justify-center gap-3"
              >
                <Icon name="robot" className="w-5 h-5" />
                افتح صفحة المحادثة
              </button>
            </div>
          </div>

          <div className="flex-1 w-full max-w-lg relative">
            <div className="absolute top-0 right-0 w-72 h-72 bg-orange-300 rounded-full mix-blend-multiply filter blur-3xl opacity-20 animate-blob" />
            <div className="absolute -bottom-8 left-0 w-72 h-72 bg-purple-300 rounded-full mix-blend-multiply filter blur-3xl opacity-20 animate-blob animation-delay-2000" />

            <div className="relative z-10 transform hover:scale-105 transition-transform duration-500">
              <img
                src="/hero-support.svg"
                width={800}
                height={600}
                alt="رسم توضيحي لشات دعم خيالي وسياسات تجريبية"
                className="rounded-3xl shadow-2xl border-4 border-white object-cover h-[400px] w-full bg-orange-50"
              />
              <div className="absolute -bottom-6 -right-6 bg-white p-4 rounded-2xl shadow-xl flex items-center gap-4">
                <div className="w-12 h-12 bg-green-100 rounded-full flex items-center justify-center text-green-600">
                  <Icon name="check" className="w-6 h-6" />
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
