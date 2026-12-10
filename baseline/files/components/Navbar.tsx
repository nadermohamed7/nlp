import React from 'react';
import { Page } from '../types';
import { DEMO_COMPANY_NAME } from '../constants/demo';

interface NavbarProps {
  onNavigate: (page: Page) => void;
}

export const Navbar: React.FC<NavbarProps> = ({ onNavigate }) => {
  const [isScrolled, setIsScrolled] = React.useState(false);

  React.useEffect(() => {
    const handleScroll = () => {
      setIsScrolled(window.scrollY > 20);
    };
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  return (
    <nav className={`fixed top-0 left-0 right-0 z-40 transition-all duration-300 ${
      isScrolled ? 'bg-white/90 backdrop-blur-md shadow-md py-3' : 'bg-transparent py-5'
    }`}>
      <div className="container mx-auto px-6 flex items-center justify-between">
        {/* Logo */}
        <div 
          className="flex items-center gap-2 cursor-pointer group"
          onClick={() => onNavigate('home')}
        >
          <div className="w-10 h-10 bg-[#FF5A00] rounded-xl flex items-center justify-center text-white font-bold text-xl shadow-lg shadow-orange-500/30 group-hover:scale-105 transition-transform">
            لق
          </div>
          <span className="text-2xl font-bold text-gray-800 tracking-tight group-hover:text-[#FF5A00] transition-colors">{DEMO_COMPANY_NAME}</span>
        </div>

        {/* Links */}
        <div className="hidden md:flex items-center gap-8">
          <button onClick={() => onNavigate('home')} className="text-gray-600 hover:text-[#FF5A00] font-semibold transition-colors">الرئيسية</button>
          <button onClick={() => onNavigate('home')} className="text-gray-600 hover:text-[#FF5A00] font-semibold transition-colors">المميزات</button>
          <button onClick={() => onNavigate('home')} className="text-gray-600 hover:text-[#FF5A00] font-semibold transition-colors">إحصائيات</button>
          <button onClick={() => onNavigate('home')} className="text-gray-600 hover:text-[#FF5A00] font-semibold transition-colors">تواصل معنا</button>
        </div>

        {/* Login Button */}
        <button 
          onClick={() => onNavigate('login')}
          className="bg-gray-900 hover:bg-[#FF5A00] text-white px-6 py-2 rounded-full font-bold transition-all duration-300 shadow-lg hover:shadow-orange-500/40"
        >
          تسجيل الدخول
        </button>
      </div>
    </nav>
  );
};
