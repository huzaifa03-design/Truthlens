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
  preferences: UserPreferenceState;
}

export type UserPreferenceState = UserPreferences;

export interface DetectionIndicator {
  indicator_type: string;
  source_modality?: string;
  severity: 'low' | 'medium' | 'high';
  description: string;
  evidence?: string | null;
  model_or_rule?: string | null;
  confidence?: number | null;
  bounding_box?: number[] | null;
  timestamp_seconds?: number | null;
  timestamp_end_seconds?: number | null;
}

export interface LegalReference {
  title: string;
  section_code: string;
  official_source_url: string;
}

export interface HighlightedPhrase {
  phrase: string;
  start: number;
  end: number;
  reason: string;
  severity: string;
}

export interface DetectionResult {
  id?: number | null;
  analysis_uid?: string | null;
  job_id?: string | null;
  modality: 'url' | 'text' | 'image' | 'video' | 'audio' | 'qr';
  status: string;
  progress_percent: number;
  progress_stage: string;
  input_summary: string;
  risk_level: 'Low Risk' | 'Suspicious' | 'High Risk' | 'Inconclusive';
  fraud_risk_level: 'Low Risk' | 'Suspicious' | 'High Risk' | 'Inconclusive';
  manipulation_risk_level: 'Low Risk' | 'Suspicious' | 'High Risk' | 'Inconclusive' | 'Not Applicable';
  fraud_category: string;
  model_confidence?: number | null;
  manipulation_model_confidence?: number | null;
  model_name?: string | null;
  model_version?: string | null;
  model_availability?: string | null;
  rule_risk_score?: number | null;
  media_manipulation_status?: string | null;
  processing_time_ms?: number | null;
  limitations?: string | null;
  provenance_status?: string | null;
  provenance?: Record<string, any>;
  audio_analysis?: Record<string, any>;
  highlighted_phrases?: HighlightedPhrase[];
  indicators: DetectionIndicator[];
  explanation: string;
  precautions: string[];
  legal_references: LegalReference[];
  metadata: Record<string, any>;
  safety_note: string;
  created_at?: string | null;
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

export interface CampaignCluster {
  id: number;
  cluster_uid: string;
  campaign_category: string;
  title: string;
  summary: string;
  modalities: string[];
  report_count: number;
  matching_signals: string[];
  masked_identifiers: string[];
  correlation_strength: string;
  verification_status: string;
  recommended_precautions: string[];
  is_demo_synthetic: boolean;
}

export interface ModelStatusEntry {
  id: string;
  model_name: string;
  model_version: string;
  modality: string;
  dataset_used: string;
  training_status: string;
  evaluation_status: string;
  checkpoint_availability: string;
  supported_languages: string[];
  last_evaluation_date?: string | null;
  metrics?: Record<string, any> | null;
  inference_availability: string;
}
