'use client';

import { Sidebar } from '@/components/chat/Sidebar';
import { ChatContainer } from '@/components/chat/ChatContainer';

export default function HomePage() {
  return (
    <div className="min-h-screen bg-background">
      <Sidebar />
      <ChatContainer />
    </div>
  );
}
