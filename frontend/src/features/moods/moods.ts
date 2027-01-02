export type Mood = 1 | 2 | 3 | 4 | 5;

export const MOODS: { value: Mood; label: string; color: string; ink: string }[] = [
  { value: 1, label: 'Rough', color: '#33476a', ink: '#ffffff' },
  { value: 2, label: 'Low', color: '#3f74a8', ink: '#ffffff' },
  { value: 3, label: 'Calm', color: '#59a6dc', ink: '#06182a' },
  { value: 4, label: 'Good', color: '#98d5fb', ink: '#06182a' },
  { value: 5, label: 'Great', color: '#e6f6ff', ink: '#06182a' },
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
