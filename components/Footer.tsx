import React from 'react';
import { DEMO_COMPANY_NAME } from '../constants/demo';

export const Footer: React.FC = () => {
  return (
    <footer className="bg-gray-50 border-t border-gray-200 py-8">
      <div className="container mx-auto px-6">
        <div className="flex flex-col md:flex-row justify-between items-center gap-4">
          <p className="text-gray-500 text-sm">© {new Date().getFullYear()} <span dir="ltr">{DEMO_COMPANY_NAME}</span> · مشروع تجريبي</p>
          <p className="text-gray-400 text-xs">بيانات وأسعار وسياسات خيالية لأغراض أكاديمية فقط</p>
        </div>
      </div>
    </footer>
  );
};
