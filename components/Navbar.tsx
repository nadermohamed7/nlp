import React from 'react';
import { Page } from '../types';
import { COMPANY_NAME } from '../constants/demo';
import { Icon } from './Icon';

interface NavbarProps {
  onNavigate: (page: Page) => void;
}

export const Navbar: React.FC<NavbarProps> = ({ onNavigate }) => {
  const [isScrolled, setIsScrolled] = React.useState(false);

  React.useEffect(() => {
    const handleScroll = () => setIsScrolled(window.scrollY > 20);
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const goHome = () => {
    onNavigate('home');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <nav className={`fixed top-0 left-0 right-0 z-40 transition-all duration-300 ${
      isScrolled ? 'bg-white/90 backdrop-blur-md shadow-md py-3' : 'bg-transparent py-5'
    }`}>
      <div className="container mx-auto px-6 flex items-center justify-between">
        <button className="flex items-center gap-2 cursor-pointer group" onClick={goHome}>
          <div className="w-10 h-10 bg-[#FF5A00] rounded-xl flex items-center justify-center text-white font-bold text-lg shadow-lg shadow-orange-500/30 group-hover:scale-105 transition-transform" dir="ltr">
            <Icon name="robot" className="w-5 h-5" />
          </div>
          <span className="text-xl sm:text-2xl font-bold text-gray-800 tracking-tight group-hover:text-[#FF5A00] transition-colors" dir="ltr">
            {COMPANY_NAME}
          </span>
        </button>

        <div className="hidden md:flex items-center gap-8">
          <button onClick={goHome} className="text-gray-600 hover:text-[#FF5A00] font-semibold transition-colors">الرئيسية</button>
          <a href="#features" className="text-gray-600 hover:text-[#FF5A00] font-semibold transition-colors">المميزات</a>
          <a href="#stats" className="text-gray-600 hover:text-[#FF5A00] font-semibold transition-colors">إحصائيات</a>
          <button onClick={() => onNavigate('chat')} className="text-gray-600 hover:text-[#FF5A00] font-semibold transition-colors">المحادثة</button>
        </div>

        <button
          onClick={() => onNavigate('chat')}
          className="bg-gray-900 hover:bg-[#FF5A00] text-white px-5 py-2 rounded-full font-bold transition-all duration-300 shadow-lg hover:shadow-orange-500/40 flex items-center gap-2"
        >
          <Icon name="comments" className="w-4 h-4" />
          ابدأ المحادثة
        </button>
      </div>
    </nav>
  );
};
