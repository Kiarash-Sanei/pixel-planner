'use client';

import { useRef, useState, type FormEvent } from 'react';
import { formatDay, formatWeekday, isDateKey, parts, shiftDay, toDate } from '@/lib/dates';
import { MAX_NOTE_LENGTH, MAX_TAGS, MAX_TAG_LENGTH } from '@/lib/entries';
import { MOODS, PRESET_TAGS, sameTag, tagLabel, type Mood } from '@/lib/moods';
import { ChevronLeft, ChevronRight, MoodIcon } from './icons';

export type Draft = { mood: Mood | null; tags: string[]; note: string };

type Props = {
  today: string;
  date: string;
  value: Draft;
  saved: boolean;
  dirty: boolean;
  onSelectDate: (key: string) => void;
  onEdit: (draft: Draft) => void;
  onSave: (draft: Draft, announce: boolean) => void;
  onRemove: () => void;
  notify: (message: string) => void;
};

export default function Logger(props: Props) {
  const { today, date, value, saved, dirty, onSelectDate, onEdit, onSave, onRemove, notify } = props;
  const [tagText, setTagText] = useState('');
  const picker = useRef<HTMLInputElement>(null);
  const isToday = date === today;
  const day = toDate(date);

  // Tags save straight away once the day has a mood; before that they wait in the draft.
  const setTags = (tags: string[]) => {
    const next = { ...value, tags };
    if (next.mood) onSave(next, false);
    else onEdit(next);
  };

  const addTag = (tag: string) => {
    if (value.tags.length >= MAX_TAGS) {
      notify(`Up to ${MAX_TAGS} tags per day.`);
      return false;
    }
    setTags([...value.tags, tag]);
    return true;
  };

  const hasTag = (tag: string) => value.tags.some(t => sameTag(t, tag));
  const toggleTag = (tag: string) =>
    hasTag(tag) ? setTags(value.tags.filter(t => !sameTag(t, tag))) : addTag(tag);

  const submitTag = (event: FormEvent) => {
    event.preventDefault();
    const text = tagText.trim();
    if (!text) return;
    // Typing a preset's name picks that preset.
    const preset = Object.keys(PRESET_TAGS).find(key => sameTag(PRESET_TAGS[key], text));
    const tag = preset ?? text;
    if (hasTag(tag)) notify('Tag already added.');
    else if (addTag(tag)) setTagText('');
  };

  const openPicker = () => {
    try {
      picker.current?.showPicker();
    } catch {
      picker.current?.focus();
    }
  };

  const customTags = value.tags.filter(tag => !Object.keys(PRESET_TAGS).some(key => sameTag(key, tag)));

  return (
    <section className="panel" aria-labelledby="logger-heading">
      <div className="date-nav">
        <button type="button" className="icon-btn" aria-label="Previous day" onClick={() => onSelectDate(shiftDay(date, -1))}>
          <ChevronLeft />
        </button>
        <div className="date-center">
          <h1 id="logger-heading" className="date-title">
            {isToday ? `Today · ${formatDay(day)}` : formatDay(day)}
          </h1>
          <div className="date-sub-row">
            <span>{formatWeekday(day)}, {parts(date).year}</span>
            <input ref={picker} type="date" className="sr-date-input" aria-label="Pick date" tabIndex={-1}
              max={today} value={date}
              onChange={e => isDateKey(e.target.value) && onSelectDate(e.target.value)} />
            <button type="button" className="mini-link" onClick={openPicker}>Pick date</button>
            {!isToday && (
              <button type="button" className="mini-link" onClick={() => onSelectDate(today)}>Today</button>
            )}
          </div>
        </div>
        <button type="button" className="icon-btn" aria-label="Next day" disabled={date >= today}
          onClick={() => onSelectDate(shiftDay(date, 1))}>
          <ChevronRight />
        </button>
      </div>

      <p className="prompt-line">How does this day feel?</p>
      <div className="mood-row" role="group" aria-label="Mood rating">
        {MOODS.map(({ value: mood, label }) => (
          <button key={mood} type="button" className="mood-btn" data-mood={mood} aria-pressed={value.mood === mood}
            onClick={() => onSave({ ...value, mood }, true)}>
            <span className="mood-badge"><MoodIcon mood={mood} /></span>
            <span className="mood-label">{label}</span>
          </button>
        ))}
      </div>

      <div className="field-block">
        <div className="field-head">
          <span className="field-label">Short tags (optional)</span>
          <span className="field-meta">{value.tags.length}/{MAX_TAGS}</span>
        </div>
        <div className="chip-row">
          {[...Object.keys(PRESET_TAGS), ...customTags].map(tag => (
            <button key={tag} type="button" className="tag-chip" aria-pressed={hasTag(tag)} onClick={() => toggleTag(tag)}>
              {tagLabel(tag)}
            </button>
          ))}
        </div>
        <form className="custom-tag-row" autoComplete="off" onSubmit={submitTag}>
          <input type="text" maxLength={MAX_TAG_LENGTH} placeholder="Add a short tag…" aria-label="Add a short tag"
            value={tagText} onChange={e => setTagText(e.target.value)} />
          <button type="submit" className="btn-soft">Add</button>
        </form>
      </div>

      <div className="field-block">
        <div className="field-head">
          <label htmlFor="note" className="field-label">One-line note (optional)</label>
          <span className="field-meta">{dirty ? 'Unsaved changes' : saved ? 'Saved locally' : ''}</span>
        </div>
        <textarea id="note" rows={2} maxLength={MAX_NOTE_LENGTH} placeholder="What stood out today?" value={value.note}
          onChange={e => onEdit({ ...value, note: e.target.value })}
          onKeyDown={e => {
            if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
              e.preventDefault();
              onSave(value, true);
            }
          }} />
        <div className="logger-footer">
          <button type="button" className="btn-primary" onClick={() => onSave(value, true)}>Save</button>
          {saved && <button type="button" className="btn-danger-ghost" onClick={onRemove}>Remove</button>}
        </div>
      </div>
    </section>
  );
}
