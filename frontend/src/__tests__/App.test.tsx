import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { vi } from 'vitest';
import { AppProvider } from '../context/AppContext';
import { AppRoutes } from '../App';

// Mock axios-based api module cleanly so navigation tests run without needing live backend
vi.mock('../services/api', () => {
  const mockGet = vi.fn((url: string) => {
    if (url === '/tips/daily') {
      return Promise.resolve({
        data: {
          id: 1,
          title: 'Never Share Your OTP',
          content: 'Banks never ask for OTPs.',
          category: 'OTP & Banking',
          action_step: 'Hang up immediately.',
          day_order: 1,
          is_bookmarked: false,
        },
      });
    }
    if (url === '/alerts') return Promise.resolve({ data: [] });
    if (url === '/dashboard') {
      return Promise.resolve({
        data: {
          authenticated: false,
          learning_progress: { completed_tutorials: 0, total_tutorials: 12, quiz_attempts: 0, bookmarked_tips: 0, total_tips: 52, current_streak: 0 },
          recent_detections: [],
        },
      });
    }
    if (url === '/laws') return Promise.resolve({ data: { disclaimer: 'Awareness only', laws: [] } });
    if (url === '/tutorials') return Promise.resolve({ data: [] });
    if (url === '/quizzes') return Promise.resolve({ data: [] });
    if (url === '/achievements') return Promise.resolve({ data: [] });
    if (url === '/tips') return Promise.resolve({ data: [] });
    if (url === '/chat/history') return Promise.resolve({ data: [] });
    return Promise.resolve({ data: {} });
  });

  return {
    default: {
      get: mockGet,
      post: vi.fn(() => Promise.resolve({ data: {} })),
      put: vi.fn(() => Promise.resolve({ data: {} })),
      delete: vi.fn(() => Promise.resolve({ data: {} })),
      interceptors: { request: { use: vi.fn() } },
    },
  };
});

describe('SafeNet Navigation & Core Pages', () => {
  it('renders Home Dashboard with required heading, tagline, and navigation links', async () => {
    render(
      <AppProvider>
        <MemoryRouter initialEntries={['/']}>
          <AppRoutes />
        </MemoryRouter>
      </AppProvider>
    );

    expect(await screen.findByText('Welcome to SafeNet!')).toBeInTheDocument();
    expect(screen.getAllByText('Learn. Stay Alert. Stay Safe.').length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText('Scam Checker').length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText('Cyber Laws').length).toBeGreaterThanOrEqual(1);
  });

  it('switches between all 5 Scam Checker tabs', async () => {
    render(
      <AppProvider>
        <MemoryRouter initialEntries={['/scam-checker']}>
          <AppRoutes />
        </MemoryRouter>
      </AppProvider>
    );

    expect(await screen.findByText('Multimodal AI Scam Checker')).toBeInTheDocument();

    fireEvent.click(screen.getByText('Text Message'));
    expect(screen.getByText('Paste SMS, WhatsApp Message, or Email Content')).toBeInTheDocument();

    fireEvent.click(screen.getByText('Image Detection'));
    expect(screen.getByText(/Drag & drop a screenshot or image here/i)).toBeInTheDocument();

    fireEvent.click(screen.getByText('Video Detection'));
    expect(screen.getByText(/Upload Suspicious Video/i)).toBeInTheDocument();

    fireEvent.click(screen.getByText('QR Code Detection'));
    expect(screen.getByText(/Live Camera QR Scanner/i)).toBeInTheDocument();
  });

  it('navigates to Emergency Help and displays 1930 helpline', async () => {
    render(
      <AppProvider>
        <MemoryRouter initialEntries={['/emergency']}>
          <AppRoutes />
        </MemoryRouter>
      </AppProvider>
    );

    expect(await screen.findByText(/Call 1930 & Report at cybercrime\.gov\.in/i)).toBeInTheDocument();
    expect(screen.getByText(/Call 1930 Now/i)).toBeInTheDocument();
  });
});
