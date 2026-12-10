import React from 'react';
import { Page } from '../types';

interface LoginPageProps {
  onNavigate: (page: Page) => void;
}

export const LoginPage: React.FC<LoginPageProps> = ({ onNavigate }) => {
  return (
    <section className="min-h-[90vh] flex items-center justify-center bg-gray-50 px-4 pt-24 pb-12 relative overflow-hidden">
      {/* Background Decor */}
      <div className="absolute top-[-10%] right-[-5%] w-96 h-96 bg-orange-200 rounded-full mix-blend-multiply filter blur-3xl opacity-30 animate-blob"></div>
      <div className="absolute bottom-[-10%] left-[-5%] w-96 h-96 bg-purple-200 rounded-full mix-blend-multiply filter blur-3xl opacity-30 animate-blob animation-delay-2000"></div>

      <div className="bg-white w-full max-w-md rounded-3xl shadow-2xl p-8 md:p-12 relative z-10 border border-gray-100">
        <div className="text-center mb-8">
          <h2 className="text-3xl font-bold text-gray-900 mb-2">مرحباً بعودتك! 👋</h2>
          <p className="text-gray-500">واجهة دخول تجريبية؛ مش مطلوبة لاستخدام الشات المحلي</p>
        </div>

        <form className="space-y-6" onSubmit={(e) => e.preventDefault()}>
          <div>
            <label className="block text-gray-700 font-bold mb-2 text-sm">البريد الإلكتروني</label>
            <div className="relative">
              <span className="absolute right-4 top-3.5 text-gray-400"><i className="fa-solid fa-envelope"></i></span>
              <input type="email" className="w-full bg-gray-50 border border-gray-200 rounded-xl py-3 pr-12 pl-4 focus:outline-none focus:border-[#FF5A00] focus:ring-1 focus:ring-[#FF5A00] transition-colors" placeholder="name@example.com" />
            </div>
          </div>

          <div>
            <label className="block text-gray-700 font-bold mb-2 text-sm">كلمة المرور</label>
            <div className="relative">
              <span className="absolute right-4 top-3.5 text-gray-400"><i className="fa-solid fa-lock"></i></span>
              <input type="password" className="w-full bg-gray-50 border border-gray-200 rounded-xl py-3 pr-12 pl-4 focus:outline-none focus:border-[#FF5A00] focus:ring-1 focus:ring-[#FF5A00] transition-colors" placeholder="••••••••" />
            </div>
          </div>

          <div className="flex items-center justify-between text-sm">
            <label className="flex items-center text-gray-500 cursor-pointer">
              <input type="checkbox" className="ml-2 accent-[#FF5A00]" />
              <span>تذكرني</span>
            </label>
            <a href="#" className="text-[#FF5A00] font-bold hover:underline">نسيت كلمة المرور؟</a>
          </div>

          <button className="w-full bg-[#FF5A00] text-white font-bold py-4 rounded-xl shadow-lg shadow-orange-500/30 hover:bg-orange-600 transition-all transform hover:scale-[1.02]">
            تسجيل الدخول
          </button>
        </form>

        <div className="mt-8 pt-6 border-t border-gray-100 text-center">
          <p className="text-gray-600">
            معندكش حساب؟{' '}
            <button onClick={() => onNavigate('signup')} className="text-[#FF5A00] font-bold hover:underline">
              أنشئ حساب جديد
            </button>
          </p>
        </div>
      </div>
    </section>
  );
};
