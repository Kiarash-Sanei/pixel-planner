'use client';

import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { errorText } from '@/shared/lib/api';

const UNDO_MS = 9000;

type Notices = {
  notify: (message: string, ms?: number) => void;
  /** Offer to reverse something that has just been done. */
  offerUndo: (message: string, undo: () => Promise<unknown>) => void;
};

const Context = createContext<Notices | null>(null);
export const useNotices = () => useContext(Context)!;

export default function NoticesProvider({ children }: { children: ReactNode }) {
  const [message, setMessage] = useState('');
  const [undo, setUndo] = useState<{ message: string; run: () => Promise<unknown> } | null>(null);
  const toast = useRef<HTMLDivElement>(null);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);

  const notify = useCallback((text: string, ms = 2400) => {
    setMessage(text);
    // The top layer keeps the toast above open dialogs.
    const node = toast.current;
    if (node?.matches(':popover-open')) node.hidePopover();
    node?.showPopover?.();
    clearTimeout(timer.current);
    timer.current = setTimeout(() => node?.hidePopover?.(), ms);
  }, []);
  useEffect(() => () => clearTimeout(timer.current), []);

  useEffect(() => {
    if (!undo) return;
    const expire = setTimeout(() => setUndo(null), UNDO_MS);
    return () => clearTimeout(expire);
  }, [undo]);

  const value = useMemo(() => ({
    notify,
    offerUndo: (text: string, run: () => Promise<unknown>) => setUndo({ message: text, run }),
  }), [notify]);

  const applyUndo = async () => {
    if (!undo) return;
    setUndo(null);
    try {
      await undo.run();
      notify('Restored');
    } catch (error) {
      notify(errorText(error), 6000);
    }
  };

  return (
    <Context value={value}>
      {children}
      {undo && (
        <div className="undo-bar" role="status">
          <span>{undo.message}</span>
          <button type="button" className="btn-ghost" onClick={applyUndo}>Undo</button>
        </div>
      )}
      <div id="toast" ref={toast} popover="manual" role="status">{message}</div>
    </Context>
  );
}
