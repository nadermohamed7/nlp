import React from 'react';
import { Page } from '../types';

interface SignupPageProps {
  onNavigate: (page: Page) => void;
}

export const SignupPage: React.FC<SignupPageProps> = ({ onNavigate }) => {
  return (
    <section className="min-h-[90vh] flex items-center justify-center bg-gray-50 px-4 pt-24 pb-12 relative overflow-hidden">
      {/* Background Decor */}
      <div className="absolute top-0 right-0 w-full h-full bg-white opacity-40 z-0"></div>
      <div className="absolute top-[-20%] left-[-10%] w-[600px] h-[600px] bg-orange-100 rounded-full mix-blend-multiply filter blur-[100px] opacity-50 animate-blob"></div>
      
      <div className="bg-white w-full max-w-md rounded-3xl shadow-2xl p-8 md:p-12 relative z-10 border border-gray-100">
        <div className="text-center mb-8">
          <h2 className="text-3xl font-bold text-gray-900 mb-2">حساب جديد 🚀</h2>
          <p className="text-gray-500">واجهة أكاديمية تجريبية؛ مفيش إنشاء حساب فعلي</p>
        </div>

        <form className="space-y-5" onSubmit={(e) => e.preventDefault()}>
          <div>
            <label className="block text-gray-700 font-bold mb-2 text-sm">الاسم بالكامل</label>
            <div className="relative">
              <span className="absolute right-4 top-3.5 text-gray-400"><i className="fa-solid fa-user"></i></span>
              <input type="text" className="w-full bg-gray-50 border border-gray-200 rounded-xl py-3 pr-12 pl-4 focus:outline-none focus:border-[#FF5A00] focus:ring-1 focus:ring-[#FF5A00] transition-colors" placeholder="محمد أحمد" />
            </div>
          </div>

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

          <div>
            <label className="block text-gray-700 font-bold mb-2 text-sm">تأكيد كلمة المرور</label>
            <div className="relative">
              <span className="absolute right-4 top-3.5 text-gray-400"><i className="fa-solid fa-lock-open"></i></span>
              <input type="password" className="w-full bg-gray-50 border border-gray-200 rounded-xl py-3 pr-12 pl-4 focus:outline-none focus:border-[#FF5A00] focus:ring-1 focus:ring-[#FF5A00] transition-colors" placeholder="••••••••" />
            </div>
          </div>

          <button className="w-full bg-[#FF5A00] text-white font-bold py-4 rounded-xl shadow-lg shadow-orange-500/30 hover:bg-orange-600 transition-all transform hover:scale-[1.02] mt-4">
            إنشاء الحساب
          </button>
        </form>

        <div className="mt-8 pt-6 border-t border-gray-100 text-center">
          <p className="text-gray-600">
            عندك حساب بالفعل؟{' '}
            <button onClick={() => onNavigate('login')} className="text-[#FF5A00] font-bold hover:underline">
              سجل دخولك
            </button>
          </p>
        </div>
      </div>
    </section>
  );
};
