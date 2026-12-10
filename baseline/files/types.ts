export interface Message {
  role: 'user' | 'model';
  text: string;
  status?: 'answer' | 'abstention' | 'unavailable' | 'error';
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

export type Page = 'home' | 'login' | 'signup' | 'chat';
