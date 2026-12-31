import { Icon } from '@/shared/ui/icons';
import type { Mood } from './moods';

const MOUTHS: Record<Exclude<Mood, 5>, string> = {
  1: 'M8.5 16.2c1-1.3 2.2-1.8 3.5-1.8s2.5.5 3.5 1.8',
  2: 'M8.5 15.5c1.5-.7 2.8-.9 3.5-.9s2 .2 3.5.9',
  3: 'M8.5 15h7',
  4: 'M8.5 14.5c1 1.4 2.2 2 3.5 2s2.5-.6 3.5-2',
};

export default function MoodIcon({ mood }: { mood: Mood }) {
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
