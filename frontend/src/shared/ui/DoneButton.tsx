import type { CSSProperties } from 'react';
import { Check } from './icons';

type Props = { name: string; done: boolean; onToggle: () => void; disabled?: boolean; style?: CSSProperties };

export default function DoneButton({ name, done, onToggle, disabled, style }: Props) {
  return (
    <button type="button" className={`done-button${done ? ' is-done' : ''}`} style={style} aria-pressed={done} disabled={disabled}
      aria-label={`Done: ${name}`} title={done ? 'Mark as not done' : 'Mark as done'}
      // The timeline underneath must not start a drag or add an event.
      onPointerDown={e => e.stopPropagation()}
      onClick={e => {
        e.stopPropagation();
        onToggle();
      }}><Check /></button>
  );
}
