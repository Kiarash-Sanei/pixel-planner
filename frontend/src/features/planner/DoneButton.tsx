import type { CSSProperties } from 'react';
import { Check } from '@/shared/ui/icons';
import type { PlanEvent } from './events';

type Props = { event: PlanEvent; onToggle: (event: PlanEvent) => void; style?: CSSProperties };

export default function DoneButton({ event, onToggle, style }: Props) {
  return (
    <button type="button" className={`done-button${event.done ? ' is-done' : ''}`} style={style} aria-pressed={event.done}
      aria-label={`Done: ${event.title || '(No title)'}`} title={event.done ? 'Mark as not done' : 'Mark as done'}
      // The timeline underneath must not start a drag or add an event.
      onPointerDown={e => e.stopPropagation()}
      onClick={e => {
        e.stopPropagation();
        onToggle(event);
      }}><Check /></button>
  );
}
