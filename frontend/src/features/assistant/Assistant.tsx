'use client';

import Link from 'next/link';
import { useCallback, useEffect, useRef, useState } from 'react';
import { ACTED, errorText, type Acted } from '@/shared/lib/api';
import { useNotices } from '@/shared/ui/Notices';
import { SWITCH, changeAssistant, dismissMessage, fetchAssistant, fetchComment, whatHappened, type AssistantState, type Comment, type Message } from './assistant';
import Figure, { type Mood } from './Figure';

const SETTLE_MS = 350; // Quick changes in a row get one comment.
const COMMENT_MS = 9000;
const GREETING_MS = 14_000;
const SAME_DIARY_MS = 60_000; // The diary saves while typing.
const FRESH_MS = 5 * 60_000;
const ASLEEP_MS = 3 * 60_000;
const WALK_EVERY_MS = 18_000;
const WALK_MS = 2600;
const FARTHEST = 150;

/** Pixel, the character in the corner. It comments on every change and points out what matters today. */
export default function Assistant() {
  const { notify } = useNotices();
  const [state, setState] = useState<AssistantState | null>(null);
  const [comment, setComment] = useState<Comment | null>(null);
  const [greeting, setGreeting] = useState(false);
  const [open, setOpen] = useState(false);
  const [asleep, setAsleep] = useState(false);
  const [place, setPlace] = useState({ x: 0, left: true, walking: false });
  const root = useRef<HTMLElement>(null);
  const asked = useRef(0);
  const loadedAt = useRef(0);
  const diary = useRef({ date: '', at: 0 });
  const on = state?.on ?? false;

  const load = useCallback(async () => {
    loadedAt.current = Date.now();
    const found = await fetchAssistant().catch(() => null); // Without an answer it simply stays as it was.
    if (found) setState(found);
    return found;
  }, []);

  useEffect(() => {
    load().then(found => setGreeting(Boolean(found?.on && found.messages.length)));
    const refresh = () => {
      if (document.visibilityState === 'visible' && Date.now() - loadedAt.current > FRESH_MS) load();
    };
    document.addEventListener('visibilitychange', refresh);
    return () => document.removeEventListener('visibilitychange', refresh);
  }, [load]);

  // Comment on every change the server accepted, whichever part of the site made it.
  useEffect(() => {
    if (!on) return;
    let timer: ReturnType<typeof setTimeout>;
    const react = (event: Event) => {
      const did = whatHappened((event as CustomEvent<Acted>).detail);
      if (!did) return;
      if (did.action === 'diary_saved') {
        if (diary.current.date === did.date && Date.now() - diary.current.at < SAME_DIARY_MS) return;
        diary.current = { date: did.date ?? '', at: Date.now() };
      }
      const request = ++asked.current;
      clearTimeout(timer);
      timer = setTimeout(async () => {
        const said = await fetchComment(did).catch(() => null);
        if (said && request === asked.current) {
          setGreeting(false);
          setComment(said);
        }
        load();
      }, SETTLE_MS);
    };
    window.addEventListener(ACTED, react);
    return () => {
      clearTimeout(timer);
      window.removeEventListener(ACTED, react);
    };
  }, [on, load]);

  useEffect(() => {
    if (!comment) return;
    const timer = setTimeout(() => setComment(null), COMMENT_MS);
    return () => clearTimeout(timer);
  }, [comment]);
  useEffect(() => {
    if (!greeting) return;
    const timer = setTimeout(() => setGreeting(false), GREETING_MS);
    return () => clearTimeout(timer);
  }, [greeting]);

  // It falls asleep when nobody is there, and wakes up at the first move.
  useEffect(() => {
    if (!on) return;
    let timer: ReturnType<typeof setTimeout>;
    const wake = () => {
      setAsleep(false);
      clearTimeout(timer);
      timer = setTimeout(() => setAsleep(true), ASLEEP_MS);
    };
    wake();
    const events = ['pointermove', 'pointerdown', 'keydown'];
    events.forEach(name => window.addEventListener(name, wake, { passive: true }));
    return () => {
      clearTimeout(timer);
      events.forEach(name => window.removeEventListener(name, wake));
    };
  }, [on]);

  const resting = !on || open || asleep || greeting || comment !== null;
  useEffect(() => {
    if (resting) return;
    let stop: ReturnType<typeof setTimeout>;
    const timer = setInterval(() => {
      // On small screens it would walk over what is being read.
      if (document.hidden || window.innerWidth < 720 || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
      const x = -Math.round(Math.random() * FARTHEST);
      setPlace(current => ({ x, left: x < current.x, walking: true }));
      stop = setTimeout(() => setPlace(current => ({ ...current, walking: false })), WALK_MS);
    }, WALK_EVERY_MS);
    return () => {
      clearInterval(timer);
      clearTimeout(stop);
      setPlace(current => ({ ...current, walking: false }));
    };
  }, [resting]);

  useEffect(() => {
    if (!open) return;
    const close = (event: Event) => {
      if (event instanceof KeyboardEvent ? event.key === 'Escape' : !root.current?.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener('pointerdown', close);
    document.addEventListener('keydown', close);
    return () => {
      document.removeEventListener('pointerdown', close);
      document.removeEventListener('keydown', close);
    };
  }, [open]);

  const attempt = useCallback(async (work: () => Promise<AssistantState>) => {
    try {
      const next = await work();
      setState(next);
      return next;
    } catch (error) {
      notify(errorText(error), 6000);
    }
  }, [notify]);

  useEffect(() => {
    const change = async () => {
      const next = await attempt(() => changeAssistant({ on: !on }));
      setOpen(false);
      if (next?.on) setComment({ text: "I'm back!", face: 'happy' });
      else if (next) notify('Pixel is hidden. Bring it back from the profile menu.', 5000);
    };
    window.addEventListener(SWITCH, change);
    return () => window.removeEventListener(SWITCH, change);
  }, [attempt, notify, on]);

  if (!state?.on) return null;
  const { messages, quiet, kinds } = state;
  const dismiss = (key: string) => attempt(() => dismissMessage(key));
  const shown = !open && !comment && greeting ? messages[0] : undefined;
  const mood: Mood = comment?.face ?? (asleep && !open ? 'asleep' : open || shown ? 'happy' : 'calm');

  return (
    <aside ref={root} className="buddy" aria-label="Pixel, your assistant">
      <div role="status" className="buddy-says">
        {!open && comment && <div className="buddy-bubble"><p dir="auto">{comment.text}</p></div>}
        {shown && (
          <div className="buddy-bubble">
            <MessageView message={shown} onDismiss={dismiss} onFollow={() => setGreeting(false)} />
          </div>
        )}
      </div>
      {open && (
        <section id="buddy-panel" className="buddy-bubble buddy-panel" aria-label="Messages from Pixel">
          {messages.length === 0 && <p>Nothing to point out right now. I’ll comment when you do something.</p>}
          <ul>{messages.map(message => (
            <li key={message.key}><MessageView message={message} detailed onDismiss={dismiss} onFollow={() => setOpen(false)} /></li>
          ))}</ul>
          <details>
            <summary>What Pixel talks about</summary>
            {Object.entries(kinds).map(([kind, name]) => (
              <label key={kind} className="buddy-kind">
                <input type="checkbox" checked={!quiet.includes(kind)}
                  onChange={e => attempt(() => changeAssistant({ quiet: e.target.checked ? quiet.filter(other => other !== kind) : [...quiet, kind] }))} /> {name}
              </label>
            ))}
            <p className="task-note">Fixed rules on your own data. No AI, and your diary is never quoted.</p>
          </details>
        </section>
      )}
      <button type="button" className="buddy-button" aria-expanded={open} aria-controls="buddy-panel" aria-label="Messages from Pixel"
        style={{ transform: `translateX(${place.x}px)` }} onClick={() => {
          setComment(null);
          setGreeting(false);
          setOpen(!open);
        }}>
        <span className={place.left && place.walking ? 'buddy-turn left' : 'buddy-turn'}>
          <Figure mood={mood} walking={place.walking} talking={Boolean(comment || shown)} />
        </span>
        {messages.length > 0 && !open && !comment && !shown && <span className="buddy-count" aria-hidden="true">{messages.length}</span>}
      </button>
    </aside>
  );
}

type ViewProps = { message: Message; detailed?: boolean; onDismiss: (key: string) => void; onFollow: () => void };

function MessageView({ message: { key, text, evidence, action }, detailed, onDismiss, onFollow }: ViewProps) {
  return (
    <>
      <p dir="auto">{text}</p>
      {detailed && evidence.length > 0 && (
        <details>
          <summary>Why this?</summary>
          <dl>{evidence.map(({ label, value }, index) => <div key={index}><dt dir="auto">{label}</dt><dd dir="auto">{value}</dd></div>)}</dl>
        </details>
      )}
      <div className="buddy-actions">
        {action && <Link className="buddy-action" href={action.href} onClick={onFollow}>{action.label}</Link>}
        <button type="button" className="mini-link" onClick={() => onDismiss(key)}>Dismiss</button>
      </div>
    </>
  );
}
