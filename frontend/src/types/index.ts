export type LanguageCode = 'en' | 'hi' | 'kn';

export interface UserPreferences {
  language: LanguageCode;
  senior_mode: boolean;
  dark_mode: boolean;
  high_contrast: boolean;
  voice_enabled: boolean;
  notifications_enabled: boolean;
  external_ai_consent: boolean;
}

export interface User {
  id: number;
  full_name: string;
  email: string;
  role: 'user' | 'admin';
  current_streak: number;
  created_at: string;
  preferences: UserPreferences;
}

export interface DetectionIndicator {
  indicator_type: string;
  severity: 'low' | 'medium' | 'high';
  description: string;
  evidence?: string | null;
  timestamp_seconds?: number | null;
}

export interface LegalReference {
  title: string;
  section_code: string;
  official_source_url: string;
}

export interface DetectionResult {
  id?: number | null;
  job_id?: string | null;
  modality: 'url' | 'text' | 'image' | 'video' | 'qr';
  status: string;
  progress_percent: number;
  progress_stage: string;
  input_summary: string;
  risk_level: 'Low Risk' | 'Suspicious' | 'High Risk' | 'Inconclusive';
  fraud_category: string;
  model_confidence?: number | null;
  model_name?: string | null;
  rule_risk_score?: number | null;
  media_manipulation_status?: string | null;
  indicators: DetectionIndicator[];
  explanation: string;
  precautions: string[];
  legal_references: LegalReference[];
  recommended_tutorial_slug?: string | null;
  metadata: Record<string, any>;
  safety_note: string;
  created_at?: string | null;
}

export interface Tutorial {
  id: number;
  slug: string;
  title: string;
  category: string;
  description: string;
  video_url: string;
  source_name: string;
  thumbnail_url?: string | null;
  duration_minutes: number;
  difficulty: string;
  captions_available: boolean;
  transcript_summary?: string | null;
  related_quiz_category?: string | null;
  watch_percent: number;
  completed: boolean;
}

export interface QuizQuestion {
  id: number;
  category: string;
  difficulty: string;
  question_type: string;
  question_text: string;
  scenario_payload?: Record<string, any> | null;
  options: string[];
  is_educational_simulation: boolean;
}

export interface SafetyTip {
  id: number;
  title: string;
  content: string;
  category: string;
  action_step: string;
  day_order: number;
  is_bookmarked: boolean;
}

export interface CyberLaw {
  id: number;
  title: string;
  section_code: string;
  category: string;
  simple_explanation: string;
  example_scenario: string;
  applicability: string;
  fraud_categories: string[];
  official_source_url: string;
  last_verified_date: string;
}

export interface ScamAlert {
  id: number;
  title: string;
  category: string;
  severity: string;
  summary: string;
  safety_action: string;
  source_name: string;
  source_url: string;
  published_date: string;
}

export interface ChatCitation {
  title: string;
  organization: string;
  source_url: string;
  snippet: string;
}

export interface ChatMessage {
  id: number;
  role: 'user' | 'assistant';
  content: string;
  citations: ChatCitation[];
  mode_used: string;
  created_at: string;
}
