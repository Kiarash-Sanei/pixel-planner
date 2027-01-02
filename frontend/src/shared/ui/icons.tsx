import type { ReactNode } from 'react';

export function Icon({ size, stroke = 1.9, children }: { size: number; stroke?: number; children: ReactNode }) {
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
export const Robot = () => <Icon size={18}><rect width="16" height="11" x="4" y="8" rx="3" /><path d="M12 8V4M9 13v1M15 13v1M1.5 12.5v3M22.5 12.5v3" /></Icon>;
export const LogOut = () => <Icon size={18}><path d="M10 4H5v16h5M15 8l4 4-4 4M19 12H10" /></Icon>;
export const Search = () => <Icon size={18}><circle cx="11" cy="11" r="6.5" /><path d="m16 16 4.5 4.5" /></Icon>;
export const Archive = () => <Icon size={18}><path d="M12 4v10M8 10.5l4 4 4-4M4.5 16v3.5h15V16" /></Icon>;
export const Smile = () => <Icon size={18}><rect width="16" height="14" x="4" y="6" rx="3" /><path d="M8 6V3M16 6V3M9 11v1.5M15 11v1.5M9 16h6" /></Icon>;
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
