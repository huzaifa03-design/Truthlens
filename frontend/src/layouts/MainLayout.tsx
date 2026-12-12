import React from 'react';
import { Navbar } from '../components/Navbar';
import { FloatingChatbot } from '../components/FloatingChatbot';

export const MainLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  return (
    <div className="min-h-screen flex flex-col bg-[#F8F7FF] dark:bg-[#0E0F1D]">
      <Navbar />
      <main className="flex-1 lg:pl-64 pb-20 lg:pb-8">
        <div className="max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-5 sm:py-7">
          {children}
        </div>
      </main>
      <FloatingChatbot />
    </div>
  );
};
