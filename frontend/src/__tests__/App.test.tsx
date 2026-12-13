import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import { AppProvider } from '../context/AppContext';
import { AppRoutes } from '../App';

if (typeof globalThis.ResizeObserver === 'undefined') {
  globalThis.ResizeObserver = class ResizeObserver {
    observe() {}
    unobserve() {}
    disconnect() {}
  } as any;
}

// Mock axios-based api module so UI navigation tests run cleanly without a live backend
vi.mock('../services/api', () => {
  const mockGet = vi.fn((url: string) => {
    if (url === '/alerts') return Promise.resolve({ data: [] });
    if (url === '/dashboard') {
      return Promise.resolve({
        data: {
          authenticated: false,
          actual_stats: {
            total_analyses: 0,
            high_risk_detected: 0,
            by_modality: [],
            community_reports: 0,
            active_campaign_clusters: 0,
          },
          emerging_scam_categories: [],
          recent_detections: [],
        },
      });
    }
    if (url === '/laws') return Promise.resolve({ data: { disclaimer: 'Awareness only', laws: [] } });
    if (url === '/threat-intelligence/campaigns') {
      return Promise.resolve({
        data: {
          include_demo: false,
          total_reports: 0,
          total_clusters: 0,
          category_distribution: [],
          clusters: [],
          reports: [],
          graph: { nodes: [], edges: [] },
        },
      });
    }
    if (url === '/models/status') return Promise.resolve({ data: { models: [] } });
    if (url === '/models/metrics') return Promise.resolve({ data: { reports: [] } });
    if (url === '/chat/history') return Promise.resolve({ data: [] });
    return Promise.resolve({ data: {} });
  });

  return {
    default: {
      defaults: { baseURL: 'http://localhost:8000/api' },
      get: mockGet,
      post: vi.fn(() => Promise.resolve({ data: {} })),
      put: vi.fn(() => Promise.resolve({ data: {} })),
      delete: vi.fn(() => Promise.resolve({ data: {} })),
      interceptors: { request: { use: vi.fn() } },
    },
  };
});

describe('TruthLens Login-First Entry & Multimodal Navigation', () => {
  beforeEach(() => {
    sessionStorage.clear();
    localStorage.clear();
  });

  it('shows Login page first when unauthenticated, then opens Home Dashboard after Guest Mode', async () => {
    render(
      <AppProvider>
        <MemoryRouter initialEntries={['/']}>
          <AppRoutes />
        </MemoryRouter>
      </AppProvider>
    );

    expect(await screen.findByText('Sign In to TruthLens')).toBeInTheDocument();

    fireEvent.click(screen.getByText('Continue in Guest Mode'));

    expect(await screen.findByText('Can You Trust What You See Online?')).toBeInTheDocument();
    expect(screen.getAllByText('Detect. Verify. Explain. Protect.').length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText('URL Checker')).toBeInTheDocument();
    expect(screen.getByText('Audio Detector')).toBeInTheDocument();
  });

  it('switches between all 6 TruthLens Scam Checker tabs when Guest Mode is active', async () => {
    sessionStorage.setItem('truthlens_guest_active', '1');
    render(
      <AppProvider>
        <MemoryRouter initialEntries={['/scam-checker']}>
          <AppRoutes />
        </MemoryRouter>
      </AppProvider>
    );

    expect(await screen.findByText(/TruthLens Multimodal Scam & Manipulation Checker/i)).toBeInTheDocument();

    fireEvent.click(screen.getByText('Text Message'));
    expect(screen.getByText('Message Channel')).toBeInTheDocument();

    fireEvent.click(screen.getByText('Image'));
    expect(screen.getByText(/Drag & drop an image/i)).toBeInTheDocument();

    fireEvent.click(screen.getByText('Video'));
    expect(screen.getByText(/Upload Video \(MP4, MOV, WEBM/i)).toBeInTheDocument();

    fireEvent.click(screen.getByText('Audio'));
    expect(screen.getByText(/Upload Audio Recording \(MP3, WAV, M4A, OGG/i)).toBeInTheDocument();

    fireEvent.click(screen.getByText('QR Code'));
    expect(screen.getByText(/Live Camera QR Scanner/i)).toBeInTheDocument();
  });

  it('allows direct Emergency Help access without requiring sign-in and renders Threat Intelligence', async () => {
    const emergencyView = render(
      <AppProvider>
        <MemoryRouter initialEntries={['/emergency']}>
          <AppRoutes />
        </MemoryRouter>
      </AppProvider>
    );
    expect(await screen.findByText(/Call 1930 & Report at cybercrime\.gov\.in/i)).toBeInTheDocument();
    emergencyView.unmount();

    sessionStorage.setItem('truthlens_guest_active', '1');
    render(
      <AppProvider>
        <MemoryRouter initialEntries={['/threat-intelligence']}>
          <AppRoutes />
        </MemoryRouter>
      </AppProvider>
    );
    expect(await screen.findByText(/Threat Intelligence & Scam Campaigns/i)).toBeInTheDocument();
  });
});
