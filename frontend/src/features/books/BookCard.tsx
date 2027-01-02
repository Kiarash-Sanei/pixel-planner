'use client';

import { useState, type FormEvent } from 'react';
import { useCalendar } from '@/shared/hooks/useCalendar';
import { useRequest } from '@/shared/hooks/useRequest';
import ConfirmButton from '@/shared/ui/ConfirmButton';
import DateField from '@/shared/ui/DateField';
import FormError from '@/shared/ui/FormError';
import { logReading, removeReading, type Book } from './books';

type Props = { book: Book; today: string; onEdit: () => void; onChange: () => Promise<void> };

const pagesText = (count: number) => `${count} ${count === 1 ? 'page' : 'pages'}`;

/** One book: how far it got, a form for a day's progress, and every day so far. */
export default function BookCard({ book, today, onEdit, onChange }: Props) {
  const calendar = useCalendar();
  const [picked, setPicked] = useState<string | null>(null);
  const [typed, setTyped] = useState<string | null>(null);
  const { busy, error, setError, run } = useRequest();
  const date = picked ?? today;
  const page = typed ?? String(book.days.find(day => day.date === date)?.page ?? '');
  const percent = Math.floor(book.page / book.pages * 100);

  const submit = (event: FormEvent) => {
    event.preventDefault();
    run(async () => {
      await logReading(book.id, date, Number(page));
      await onChange();
      setTyped(null);
    });
  };

  return (
    <li className="book-card">
      <div className="chart-head">
        <h3><bdi>{book.name}</bdi></h3>
        <button type="button" className="mini-link" onClick={onEdit}>Edit book</button>
      </div>
      <p className="task-note">{book.finished ? `Finished · ${pagesText(book.pages)}` : `Page ${book.page} of ${book.pages} · ${percent}%`}</p>
      <div className="book-bar" aria-hidden="true"><div style={{ width: `${percent}%` }} /></div>
      {book.pace && (
        <p className="task-note">About {book.pace.per_day} pages a day lately. At this pace you’ll finish on {calendar.full(book.pace.finish)}.</p>
      )}
      {book.target && !book.finished && (
        <p className={book.target < today || (book.pace && book.pace.finish > book.target) ? 'task-note late' : 'task-note'}>
          Finish by {calendar.full(book.target)}{book.needed_per_day ? `: ${pagesText(book.needed_per_day)} a day` : ', which has passed'}
        </p>
      )}

      <form className="form book-form" onSubmit={submit}>
        <DateField label="Day" max={today} value={date} onChange={day => { setPicked(day); setTyped(null); setError(''); }} />
        <label>Page reached
          <input type="number" inputMode="numeric" required min={1} max={book.pages} value={page} onChange={e => setTyped(e.target.value)} />
        </label>
        <button type="submit" className="btn-soft" disabled={busy}>Save progress</button>
      </form>
      <FormError>{error}</FormError>

      {book.days.length > 0 && (
        <details>
          <summary>Progress by day ({book.days.length})</summary>
          <ul className="book-days">
            {[...book.days].reverse().map(day => (
              <li key={day.date}>
                <span title={calendar.other(day.date)}>{calendar.full(day.date)}</span>
                <span>{pagesText(day.read)} read, to page {day.page}</span>
                <ConfirmButton className="mini-link" label="Remove day" confirmLabel="Tap again to remove" disabled={busy}
                  onConfirm={() => run(async () => {
                    await removeReading(book.id, day.date);
                    await onChange();
                  })} />
              </li>
            ))}
          </ul>
        </details>
      )}
    </li>
  );
}
