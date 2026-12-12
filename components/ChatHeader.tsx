import React from 'react';
import { Icon } from './Icon';
import { COMPANY_NAME } from '../constants/demo';

export const ChatHeader: React.FC<{
  onClose: () => void;
  closeLabel: string;
  icon: 'xmark' | 'arrow-left';
  subtitle?: string;
  rounded?: 'top-3xl' | 'none';
  onReset?: () => void;
}> = ({ onClose, closeLabel, icon, subtitle, onReset, rounded = 'none' }) => (
  <div className={`bg-gradient-to-r from-[#FF5A00] to-orange-500 p-4 flex items-center justify-between text-white shadow-md z-10 ${rounded === 'top-3xl' ? 'rounded-t-3xl' : ''}`}>
    <div className="flex items-center gap-3">
      <div className="w-10 h-10 bg-white/20 rounded-full flex items-center justify-center backdrop-blur-sm border border-white/30">
        <Icon name="robot" className="w-5 h-5" />
      </div>
      <div>
        <h1 className="font-bold text-lg leading-tight">أسامة · <span dir="ltr">{COMPANY_NAME}</span></h1>
        <p className="text-orange-100 text-xs flex items-center gap-1.5">
          <span className="w-2 h-2 bg-orange-100 rounded-full" />
          {subtitle ?? 'مساعد السياسات'}
          <span className="mr-1 rounded-full border border-white/40 px-2 py-0.5 text-[10px] text-white">نسخة مبدئية</span>
        </p>
        {onReset && <button onClick={onReset} aria-label="محادثة جديدة" className="text-xs underline text-orange-100 hover:text-white">محادثة جديدة</button>}
      </div>
    </div>
    <button
      onClick={onClose}
      aria-label={closeLabel}
      title={closeLabel}
      className="w-9 h-9 bg-white/10 hover:bg-white/20 rounded-full flex items-center justify-center transition-colors backdrop-blur-sm"
    >
      <Icon name={icon} className="w-5 h-5" />
    </button>
  </div>
);
