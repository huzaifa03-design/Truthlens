import React from 'react';
import { useLocation } from 'react-router-dom';
import { Navbar } from '../components/Navbar';
import { FloatingChatbot } from '../components/FloatingChatbot';

export const MainLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const location = useLocation();
  const isAuthScreen = location.pathname === '/auth';

  return (
    <div className="min-h-screen flex flex-col bg-[#F8FAFC] dark:bg-[#080D19]">
      {!isAuthScreen && <Navbar />}
      <main className={isAuthScreen ? 'flex-1 flex items-center justify-center p-4' : 'flex-1 lg:pl-64 pb-20 lg:pb-8'}>
        <div className={isAuthScreen ? 'w-full' : 'max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-5 sm:py-7'}>
          {children}
        </div>
      </main>
      {!isAuthScreen && <FloatingChatbot />}
    </div>
  );
};
