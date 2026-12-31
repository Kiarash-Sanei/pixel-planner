'use client';

import { useEffect, useRef, useState, type RefObject } from 'react';

const REPO_URL = 'https://github.com/Kiarash-Sanei/mood-pixels';

type Props = {
  ref: RefObject<HTMLDialogElement | null>;
  onExportJson: () => void;
  onImport: (file: File) => void;
  onClearAll: () => void;
};

export default function HelpDialog({ ref, onExportJson, onImport, onClearAll }: Props) {
  const file = useRef<HTMLInputElement>(null);
  const [armed, setArmed] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  useEffect(() => () => clearTimeout(timer.current), []);

  const disarm = () => {
    clearTimeout(timer.current);
    setArmed(false);
  };
  const clear = () => {
    if (armed) {
      disarm();
      onClearAll();
      return;
    }
    setArmed(true);
    timer.current = setTimeout(() => setArmed(false), 4000);
  };

  return (
    <dialog ref={ref} aria-labelledby="help-heading" onClose={disarm}>
      <form method="dialog" className="dialog-head">
        <h2 id="help-heading">Help</h2>
        <button aria-label="Close">×</button>
      </form>

      <section className="dialog-section">
        <h3>About Mood Pixels</h3>
        <p>Log a mood each day and watch your year fill with color. Select any day in the calendar to plan it hour by hour: click or drag on the timeline to add an event, drag an event to move it, or drag its bottom edge to change its length.</p>
        <p className="dialog-hint">Your moods and events are saved to your account and only visible after logging in.</p>
      </section>

      <section className="dialog-section">
        <h3>Mood backup</h3>
        <p>Importing merges a backup by date, and you can undo it. Backups contain moods, tags and notes, but not calendar events.</p>
        <div className="dialog-btn-row">
          <button type="button" className="btn-soft" onClick={onExportJson}>Export JSON</button>
          <button type="button" className="btn-soft" onClick={() => file.current?.click()}>Import JSON</button>
          <input ref={file} type="file" accept=".json,application/json" hidden
            onChange={e => {
              const source = e.target.files?.[0];
              e.target.value = '';
              if (source) onImport(source);
            }} />
        </div>
        <div className="dialog-btn-row">
          <button type="button" className="btn-danger-ghost" onClick={clear}>
            {armed ? 'Tap again to confirm' : 'Clear all moods'}
          </button>
        </div>
      </section>

      <section className="dialog-section">
        <h3>iPhone / iPad</h3>
        <p>In Safari, tap Share → Add to Home Screen → Add.</p>
        <h3>Android</h3>
        <p>In Chrome, open the ⋮ menu and choose Install or Add to Home screen.</p>
      </section>

      <footer>
        <div className="footer-links">
          <a href={REPO_URL} target="_blank" rel="noopener noreferrer">Source code</a>
          <a href="https://github.com/peterkuo/mood-pixels" target="_blank" rel="noopener noreferrer">Based on Mood Pixels by TaiOne</a>
          <a href="/LICENSE.txt">© 2026 TaiOne · MIT License</a>
        </div>
      </footer>
    </dialog>
  );
}
