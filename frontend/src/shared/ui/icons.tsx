import type { ReactNode } from 'react';
import type { Mood } from '@/features/moods/moods';

function Icon({ size, stroke = 1.9, children }: { size: number; stroke?: number; children: ReactNode }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={stroke}
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {children}
    </svg>
  );
}

export const ChevronLeft = () => <Icon size={18}><path d="m15 18-6-6 6-6" /></Icon>;
export const ChevronRight = () => <Icon size={18}><path d="m9 18 6-6-6-6" /></Icon>;
export const ChevronDown = () => <Icon size={18}><path d="m6 9 6 6 6-6" /></Icon>;
export const User = () => <Icon size={18}><circle cx="12" cy="8" r="4" /><path d="M4.5 20a7.5 7.5 0 0 1 15 0" /></Icon>;
export const Key = () => <Icon size={18}><circle cx="8" cy="15" r="4" /><path d="m11 12 8.5-8.5M16 7l3 3" /></Icon>;
export const LogOut = () => <Icon size={18}><path d="M10 4H5v16h5M15 8l4 4-4 4M19 12H10" /></Icon>;
export const Check = () => <Icon size={14} stroke={3}><path d="m5 12.5 4.5 4.5L19 7.5" /></Icon>;
export const Heart = () => (
  <Icon size={16} stroke={2}><path d="M12 20s-7.5-4.6-7.5-10.2A4.3 4.3 0 0 1 12 7.2a4.3 4.3 0 0 1 7.5 2.6C19.5 15.4 12 20 12 20Z" /></Icon>
);
export const Lock = () => (
  <Icon size={15}>
    <rect width="18" height="11" x="3" y="11" rx="2" />
    <path d="M7 11V7a5 5 0 0 1 10 0v4" />
  </Icon>
);

const MOUTHS: Record<Exclude<Mood, 5>, string> = {
  1: 'M8.5 16.2c1-1.3 2.2-1.8 3.5-1.8s2.5.5 3.5 1.8',
  2: 'M8.5 15.5c1.5-.7 2.8-.9 3.5-.9s2 .2 3.5.9',
  3: 'M8.5 15h7',
  4: 'M8.5 14.5c1 1.4 2.2 2 3.5 2s2.5-.6 3.5-2',
};

export function MoodIcon({ mood }: { mood: Mood }) {
  if (mood === 5) {
    return (
      <Icon size={20} stroke={2}>
        <circle cx="12" cy="12" r="4.6" />
        <path d="M12 2.8V5M12 19v2.2M2.8 12H5M19 12h2.2M5.5 5.5 7 7M17 17l1.5 1.5M18.5 5.5 17 7M7 17l-1.5 1.5" />
      </Icon>
    );
  }
  return (
    <Icon size={20} stroke={2}>
      <circle cx="12" cy="12" r="9" />
      <path d="M9 10h.01M15 10h.01" strokeWidth="2.6" />
      <path d={MOUTHS[mood]} />
    </Icon>
  );
}
