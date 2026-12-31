export type Mood = 1 | 2 | 3 | 4 | 5;

export const MOODS: { value: Mood; label: string; color: string }[] = [
  { value: 1, label: 'Rough', color: '#4e5d7a' },
  { value: 2, label: 'Low', color: '#7b93a6' },
  { value: 3, label: 'Calm', color: '#cdc6b6' },
  { value: 4, label: 'Good', color: '#79a385' },
  { value: 5, label: 'Great', color: '#d99a3e' },
];

export const moodLabel = (mood: Mood) => MOODS[mood - 1].label;

// Entries store the key, so backups from the original app keep working.
export const PRESET_TAGS: Record<string, string> = {
  work: 'Work',
  rest: 'Rest',
  move: 'Exercise',
  focus: 'Focus',
  friends: 'Friends',
  family: 'Family',
  sleep: 'Sleep',
  outside: 'Outdoors',
};

export const tagLabel = (tag: string) => (Object.hasOwn(PRESET_TAGS, tag) ? PRESET_TAGS[tag] : tag);
export const sameTag = (a: string, b: string) => a.toLowerCase() === b.toLowerCase();
