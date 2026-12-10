import React from 'react';

export type IconName =
  | 'robot' | 'arrow-left' | 'paper-plane' | 'comments' | 'check' | 'bolt'
  | 'brain' | 'xmark' | 'facebook' | 'twitter' | 'linkedin' | 'check-double'
  | 'heart' | 'clock' | 'envelope' | 'lock' | 'lock-open' | 'user' | 'globe'
  | 'shield' | 'info';

const open: Record<string, string> = {
  robot: 'M12 3v3M8 6h8a3 3 0 0 1 3 3v7a3 3 0 0 1-3 3H8a3 3 0 0 1-3-3V9a3 3 0 0 1 3-3Zm1 5h.01M15 11h.01M9 16h6',
  'arrow-left': 'M19 12H5m0 0 6-6m-6 6 6 6',
  'paper-plane': 'm4 12 16-8-6 16-2.5-6.5L4 12Z',
  comments: 'M4 5h16v11H8l-4 4V5Z',
  check: 'm5 13 4 4L19 7',
  bolt: 'M13 2 4 14h6l-1 8 9-12h-6l1-8Z',
  brain: 'M9 4a3 3 0 0 0-3 3 3 3 0 0 0-1 5.8V17a3 3 0 0 0 4 2.8V4Zm6 0a3 3 0 0 1 3 3 3 3 0 0 1 1 5.8V17a3 3 0 0 1-4 2.8V4Z',
  xmark: 'M6 6l12 12M18 6 6 18',
  'check-double': 'm2 13 4 4L16 7M9 16l1 1L22 5',
  heart: 'M12 20s-7-4.4-7-9a4 4 0 0 1 7-2.5A4 4 0 0 1 19 11c0 4.6-7 9-7 9Z',
  clock: 'M12 7v5l3 2M12 21a9 9 0 1 1 0-18 9 9 0 0 1 0 18Z',
  envelope: 'M3 5h18v14H3V5Zm0 0 9 7 9-7',
  lock: 'M6 10V8a6 6 0 0 1 12 0v2M5 10h14v10H5V10Z',
  'lock-open': 'M6 10V8a6 6 0 0 1 11-3M5 10h14v10H5V10Z',
  user: 'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm-8 9a8 8 0 0 1 16 0',
  globe: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Zm-9-9h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18',
  shield: 'M12 3 5 6v5c0 5 3.5 8 7 10 3.5-2 7-5 7-10V6l-7-3Z',
  info: 'M12 11v6M12 7h.01M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Z',
};

const brands: Record<string, string> = {
  facebook: 'M14 8h3V4h-3c-3 0-5 2-5 5v3H6v4h3v8h4v-8h3l1-4h-4V9c0-.6.4-1 1-1Z',
  twitter: 'M3 3h4.5l5 6.5L18.5 3H21l-7 8.5L21.5 21H17l-5.5-7L5 21H2.5l7.7-9.3L3 3Z',
  linkedin: 'M4 9h4v12H4V9Zm2-6a2 2 0 1 1 0 4 2 2 0 0 1 0-4Zm5 6h4v1.7c.7-1.2 2-2 3.7-2 3 0 4.3 1.7 4.3 5V21h-4v-6.5c0-1.7-.6-2.6-1.9-2.6-1.4 0-2.1.9-2.1 2.6V21h-4V9Z',
};

export const Icon: React.FC<{ name: IconName; className?: string; title?: string }> = ({
  name,
  className = 'w-5 h-5',
  title,
}) => {
  const isBrand = name in brands;
  return (
    <svg
      viewBox="0 0 24 24"
      className={className}
      aria-hidden={title ? undefined : true}
      role={title ? 'img' : undefined}
      focusable="false"
      fill={isBrand ? 'currentColor' : 'none'}
      stroke={isBrand ? 'none' : 'currentColor'}
      strokeWidth={isBrand ? undefined : 1.9}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {title && <title>{title}</title>}
      <path d={isBrand ? brands[name] : open[name]} />
    </svg>
  );
};
