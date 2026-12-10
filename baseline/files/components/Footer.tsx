import React from 'react';
import { DEMO_COMPANY_NAME } from '../constants/demo';

export const Footer: React.FC = () => {
  return (
    <footer className="bg-gray-50 border-t border-gray-200 pt-16 pb-8">
      <div className="container mx-auto px-6">
        <div className="grid md:grid-cols-4 gap-8 mb-12">
          <div className="col-span-1 md:col-span-1">
             <div className="flex items-center gap-2 mb-4">
                <div className="w-8 h-8 bg-[#FF5A00] rounded-lg flex items-center justify-center text-white font-bold text-sm">
                    لق
                </div>
                <span className="text-xl font-bold text-gray-800">{DEMO_COMPANY_NAME}</span>
            </div>
            <p className="text-gray-500 text-sm leading-relaxed mb-4">
              مشروع أكاديمي لشركة خيالية. الشات بيشرح سياسات وهمية؛ مفيش دعم أو عمليات مالية فعلية.
            </p>
          </div>
          
          <div>
            <h4 className="font-bold text-gray-900 mb-4">روابط سريعة</h4>
            <ul className="space-y-2 text-sm text-gray-600">
              <li><a href="#" className="hover:text-[#FF5A00]">عن الشركة</a></li>
              <li><a href="#" className="hover:text-[#FF5A00]">الوظائف</a></li>
              <li><a href="#" className="hover:text-[#FF5A00]">الأخبار</a></li>
            </ul>
          </div>

          <div>
            <h4 className="font-bold text-gray-900 mb-4">الدعم</h4>
            <ul className="space-y-2 text-sm text-gray-600">
              <li><a href="#" className="hover:text-[#FF5A00]">مركز المساعدة</a></li>
              <li><a href="#" className="hover:text-[#FF5A00]">الشروط والأحكام</a></li>
              <li><a href="#" className="hover:text-[#FF5A00]">الخصوصية</a></li>
            </ul>
          </div>

          <div>
            <h4 className="font-bold text-gray-900 mb-4">تابعنا</h4>
            <div className="flex gap-4">
              <a href="#" className="w-10 h-10 bg-white border border-gray-200 rounded-full flex items-center justify-center text-gray-600 hover:bg-[#FF5A00] hover:text-white hover:border-[#FF5A00] transition-all">
                <i className="fa-brands fa-facebook-f"></i>
              </a>
              <a href="#" className="w-10 h-10 bg-white border border-gray-200 rounded-full flex items-center justify-center text-gray-600 hover:bg-[#FF5A00] hover:text-white hover:border-[#FF5A00] transition-all">
                <i className="fa-brands fa-twitter"></i>
              </a>
              <a href="#" className="w-10 h-10 bg-white border border-gray-200 rounded-full flex items-center justify-center text-gray-600 hover:bg-[#FF5A00] hover:text-white hover:border-[#FF5A00] transition-all">
                <i className="fa-brands fa-linkedin-in"></i>
              </a>
            </div>
          </div>
        </div>

        <div className="border-t border-gray-200 pt-8 flex flex-col md:flex-row justify-between items-center gap-4">
          <p className="text-gray-500 text-sm">© {new Date().getFullYear()} {DEMO_COMPANY_NAME} · مشروع تجريبي</p>
        </div>
      </div>
    </footer>
  );
};
