import React, { useState } from 'react';
import { Navbar } from './components/Navbar';
import { Hero } from './components/Hero';
import { Features } from './components/Features';
import { Stats } from './components/Stats';
import { Footer } from './components/Footer';
import { ChatWidget } from './components/ChatWidget';
import { ChatPage } from './components/ChatPage';
import { Page } from './types';

const App: React.FC = () => {
  const [isChatOpen, setIsChatOpen] = useState(false);
  const [currentPage, setCurrentPage] = useState<Page>('home');

  return (
    <div className="min-h-screen flex flex-col font-sans text-right" dir="rtl">
      {currentPage !== 'chat' && <Navbar onNavigate={setCurrentPage} />}

      <main className="flex-grow">
        {currentPage === 'home' && (
          <>
            <Hero onStartChat={() => setIsChatOpen(true)} onNavigate={setCurrentPage} />
            <Features />
            <Stats />
          </>
        )}
        {currentPage === 'chat' && <ChatPage onNavigate={setCurrentPage} />}
      </main>

      {currentPage !== 'chat' && <Footer />}

      {currentPage !== 'chat' && <ChatWidget isOpen={isChatOpen} setIsOpen={setIsChatOpen} />}
    </div>
  );
};

export default App;
