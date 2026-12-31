'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { api, errorText } from '@/lib/api';

const MAX_LENGTH = 20000;
const PAUSE_MS = 1000;

/** Free text for one day, saved as you type. Give it `key={date}`. */
export default function Diary({ date }: { date: string }) {
  const [text, setText] = useState<string | null>(null);
  const [status, setStatus] = useState('Loading…');
  const typed = useRef('');
  const stored = useRef<string | null>(null); // Null until loaded, so nothing can be overwritten before that.
  const saving = useRef(false);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);

  const load = useCallback(async () => {
    setStatus('Loading…');
    try {
      const found = await api<{ text: string }>('GET', `diary/${date}/`);
      stored.current = typed.current = found.text;
      setText(found.text);
      setStatus(found.text ? 'Saved' : '');
    } catch (error) {
      setStatus(errorText(error));
    }
  }, [date]);

  const save = useCallback(async () => {
    clearTimeout(timer.current);
    if (saving.current) return;
    saving.current = true;
    try {
      // Typing may continue during a save, so go on until nothing is left.
      while (stored.current !== null && typed.current !== stored.current) {
        setStatus('Saving…');
        const sent = typed.current;
        const { text: kept } = await api<{ text: string }>('PUT', `diary/${date}/`, { text: sent, base: stored.current });
        stored.current = kept;
        if (typed.current === sent) typed.current = kept;
      }
      setStatus('Saved');
    } catch (error) {
      setStatus(`Not saved. ${errorText(error)}`);
    } finally {
      saving.current = false;
    }
  }, [date]);

  useEffect(() => { load(); }, [load]);

  useEffect(() => {
    const warn = (event: BeforeUnloadEvent) => {
      if (stored.current === null || typed.current === stored.current) return;
      save();
      event.preventDefault();
    };
    window.addEventListener('beforeunload', warn);
    return () => {
      window.removeEventListener('beforeunload', warn);
      save(); // Leaving for another day.
    };
  }, [save]);

  return (
    <section className="panel" aria-labelledby="diary-heading">
      <div className="field-head">
        <h2 id="diary-heading" className="plan-title">Diary</h2>
        <span className="field-meta" role="status">{status}</span>
      </div>
      {text === null ? status !== 'Loading…' && (
        <button type="button" className="btn-soft" onClick={load}>Try again</button>
      ) : (
        <textarea className="diary-text" aria-labelledby="diary-heading" dir="auto" maxLength={MAX_LENGTH}
          placeholder="Write about this day…" value={text}
          onChange={event => {
            typed.current = event.target.value;
            setText(event.target.value);
            setStatus('Unsaved changes');
            clearTimeout(timer.current);
            timer.current = setTimeout(save, PAUSE_MS);
          }} />
      )}
    </section>
  );
}
