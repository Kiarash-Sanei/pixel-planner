'use client';

import Link from 'next/link';
import { useEffect, useRef, useState } from 'react';
import { useCalendar } from '@/shared/hooks/useCalendar';
import { api, errorText } from '@/shared/lib/api';
import Dialog from '@/shared/ui/Dialog';
import FormError from '@/shared/ui/FormError';

type Kind = 'event' | 'mood' | 'diary' | 'date' | 'reflection' | 'task' | 'book' | 'habit';
type Match = { type: Kind; date: string | null; field: string; text: string };
type Found = { query: string; matches: Match[]; total: number };

const NAMES: Record<Kind, string> = {
  event: 'Event', mood: 'Mood', diary: 'Diary', date: 'Date', reflection: 'Weekly review', task: 'Task', book: 'Book', habit: 'Habit',
};
const PLACES: Partial<Record<Kind, string>> = { task: '/tasks/', book: '/books/', habit: '/habits/' };
const placeOf = ({ type, date }: Match) => PLACES[type] ?? (type === 'reflection' ? `/review/?week=${date}` : `/${date}/`);

/** Finds text anywhere in the planner. */
export default function SearchDialog({ onClose }: { onClose: () => void }) {
  const calendar = useCalendar();
  const [text, setText] = useState('');
  const [found, setFound] = useState<Found | null>(null);
  const [error, setError] = useState('');
  const field = useRef<HTMLInputElement>(null);
  const query = text.trim();

  // An opening dialog gives the focus to its first button.
  useEffect(() => field.current?.focus(), []);

  useEffect(() => {
    setError('');
    if (query.length < 2) return setFound(null);
    let current = true;
    const timer = setTimeout(async () => {
      try {
        const answer = await api<Omit<Found, 'query'>>('POST', 'search/', { query });
        if (current) setFound({ query, ...answer });
      } catch (reason) {
        if (current) setError(errorText(reason));
      }
    }, 250);
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [query]);

  return (
    <Dialog title="Search" onClose={onClose}>
      <div className="form">
        <input ref={field} type="search" dir="auto" maxLength={100} aria-label="Search everything" placeholder="Events, tasks, diary, notes, books…"
          value={text} onChange={e => setText(e.target.value)} />
        <FormError>{error}</FormError>
      </div>
      <p className="dialog-hint" role="status">
        {!found ? 'Type at least 2 characters.' : found.total === 0 ? 'Nothing found.'
          : found.total > found.matches.length ? `The newest ${found.matches.length} of ${found.total} results` : `${found.total} ${found.total === 1 ? 'result' : 'results'}`}
      </p>
      {found && (
        <ul className="search-results">
          {found.matches.map((match, index) => (
            <li key={index}>
              <Link href={placeOf(match)} onClick={onClose}>
                <small>{NAMES[match.type]}{match.date && ` · ${calendar.long(match.date)}`}</small>
                <span dir="auto"><Marked text={match.text} query={found.query} /></span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </Dialog>
  );
}

function Marked({ text, query }: { text: string; query: string }) {
  const at = text.toLowerCase().indexOf(query.toLowerCase());
  return at < 0 ? text : <>{text.slice(0, at)}<mark>{text.slice(at, at + query.length)}</mark>{text.slice(at + query.length)}</>;
}
