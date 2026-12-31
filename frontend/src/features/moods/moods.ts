export type Mood = 1 | 2 | 3 | 4 | 5;

export const MOODS: { value: Mood; label: string; color: string; ink: string }[] = [
  { value: 1, label: 'Rough', color: '#5f7099', ink: '#ffffff' },
  { value: 2, label: 'Low', color: '#7b93a6', ink: '#1b242b' },
  { value: 3, label: 'Calm', color: '#cdc6b6', ink: '#243028' },
  { value: 4, label: 'Good', color: '#79a385', ink: '#16241b' },
  { value: 5, label: 'Great', color: '#d99a3e', ink: '#261c0c' },
];

export const moodLabel = (mood: Mood) => MOODS[mood - 1].label;

// Entries store the key, so a label can change without touching saved days.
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
