'use client';

import { useRouter } from 'next/navigation';
import { useEffect, useRef, useState } from 'react';
import { errorText } from '@/lib/api';
import { formatDay, formatWeekday, isDateKey, parts, shiftDay, toDate } from '@/lib/dates';
import type { Entry } from '@/lib/entries';
import { ChevronLeft, ChevronRight } from './icons';
import Logger, { type Draft } from './Logger';
import { useNotices } from './Notices';
import { useSession } from './Session';

const BLANK: Draft = { mood: null, tags: [], note: '' };

type Edit = { draft: Draft; base?: Entry };
type Props = { date: string; today: string; planLink?: boolean };

/** Date navigation plus the mood log for one day. Give it `key={date}`. */
export default function DayPanel({ date, today, planLink }: Props) {
  const { entries, saveDay } = useSession();
  const { notify, offerUndo } = useNotices();
  const router = useRouter();
  const picker = useRef<HTMLInputElement>(null);
  // Unsaved edits, with the stored entry they started from.
  const [edit, setEdit] = useState<Edit | null>(null);
  const saved = entries[date];
  const value: Draft = edit?.draft ?? saved ?? BLANK;
  const base = edit ? edit.base : saved;
  const day = toDate(date);
  const isToday = date === today;

  const save = async (draft: Draft, announce: boolean) => {
    if (!draft.mood) return notify('Tap a mood color first.');
    setEdit(null);
    try {
      await saveDay(date, { mood: draft.mood, tags: draft.tags, note: draft.note.trim() }, base);
      if (announce) notify('Saved');
    } catch (error) {
      // Keep what was typed, unless there is something newer.
      setEdit(current => current ?? { draft, base });
      notify(`Not saved. ${errorText(error)}`, 6000);
    }
  };

  const remove = async () => {
    setEdit(null);
    try {
      await saveDay(date, null, saved);
      offerUndo('Mood removed', () => saveDay(date, saved));
    } catch (error) {
      notify(errorText(error), 6000);
    }
  };

  // Leaving the day saves an unfinished note, as long as the day has a mood.
  const leave = useRef(() => {});
  useEffect(() => {
    leave.current = () => {
      if (edit?.draft.mood) save(edit.draft, false);
    };
  });
  useEffect(() => () => leave.current(), []);
  useEffect(() => {
    if (!edit) return;
    const warn = (event: BeforeUnloadEvent) => event.preventDefault();
    window.addEventListener('beforeunload', warn);
    return () => window.removeEventListener('beforeunload', warn);
  }, [edit]);

  const open = (key: string) => {
    if (isDateKey(key)) router.push(`/${key}/`);
  };
  const openPicker = () => {
    try {
      picker.current?.showPicker();
    } catch {
      picker.current?.focus();
    }
  };

  return (
    <section className="panel" aria-labelledby="day-heading">
      <div className="date-nav">
        <button type="button" className="icon-btn" aria-label="Previous day" onClick={() => open(shiftDay(date, -1))}>
          <ChevronLeft />
        </button>
        <div className="date-center">
          <h1 id="day-heading" className="date-title">{isToday ? `Today · ${formatDay(day)}` : formatDay(day)}</h1>
          <div className="date-sub-row">
            <span>{formatWeekday(day)}, {parts(date).year}</span>
            <input ref={picker} type="date" className="sr-date-input" aria-label="Pick date" tabIndex={-1} value={date}
              onChange={event => open(event.target.value)} />
            <button type="button" className="mini-link" onClick={openPicker}>Pick date</button>
            {!isToday && <button type="button" className="mini-link" onClick={() => open(today)}>Today</button>}
            {planLink && <button type="button" className="mini-link" onClick={() => open(date)}>Open plan</button>}
          </div>
        </div>
        <button type="button" className="icon-btn" aria-label="Next day" onClick={() => open(shiftDay(date, 1))}>
          <ChevronRight />
        </button>
      </div>

      {date > today ? <p className="prompt-line">You can log a mood once this day arrives.</p> : (
        <Logger value={value} saved={Boolean(saved)} dirty={Boolean(edit)} notify={notify}
          onEdit={draft => setEdit({ draft, base })} onSave={save} onRemove={remove} />
      )}
    </section>
  );
}
