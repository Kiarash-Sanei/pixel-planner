'use client';

import { useEffect, useRef, useState, type RefObject } from 'react';
import { asset, REPO_URL } from '@/lib/site';

type Props = {
  ref: RefObject<HTMLDialogElement | null>;
  onExportJson: () => void;
  onImport: () => void;
  onExportPng: () => void;
  onClearAll: () => void;
};

export default function HelpDialog({ ref, onExportJson, onImport, onExportPng, onClearAll }: Props) {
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
        <p>Tap one of five calm mood colors in three seconds, add optional short tags or a one-line note, and watch your Year in Pixels unfold.</p>
        <p className="dialog-hint">No account, no cloud, no ads. Your moods, tags and notes stay in this browser’s local storage. Clearing your browser’s site data deletes them, so export a backup now and then.</p>
      </section>

      <section className="dialog-section">
        <h3>Backup &amp; local data</h3>
        <p>Importing merges a backup by date, and you can undo it. Year PNG contains only your color grid and stats, never notes or tags.</p>
        <div className="dialog-btn-row">
          <button type="button" className="btn-soft" onClick={onExportJson}>Export JSON</button>
          <button type="button" className="btn-soft" onClick={onImport}>Import JSON</button>
          <button type="button" className="btn-soft" onClick={onExportPng}>Year PNG</button>
        </div>
        <div className="dialog-btn-row">
          <button type="button" className="btn-danger-ghost" onClick={clear}>
            {armed ? 'Tap again to confirm' : 'Clear all data'}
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
          <a href={asset('/LICENSE.txt')}>© 2026 TaiOne · MIT License</a>
        </div>
      </footer>
    </dialog>
  );
}
