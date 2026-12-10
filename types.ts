import type { ChatSource } from './services/chatApi';

export type Language = 'ar-EG' | 'ar-MSA' | 'en';
export type ReplyLanguage = 'auto' | Language;
export type Direction = 'rtl' | 'ltr';
export type MessageStatus =
  | 'smalltalk' | 'answered' | 'partial' | 'clarification' | 'unsupported' | 'unavailable' | 'error';

export interface Message {
  role: 'user' | 'model';
  text: string;
  status?: MessageStatus;
  language?: Language;
  dir?: Direction;
  sources?: ChatSource[];
  missing?: string[];
  timestamp: Date;
}

export interface StatItem {
  count: string;
  label: string;
  icon: string;
}

export interface FeatureItem {
  title: string;
  description: string;
  icon: string;
}

export type Page = 'home' | 'chat';
