import type { Entry } from '@/features/moods/entries';
import { moodLabel, tagLabel } from '@/features/moods/moods';
import type { DatePlan } from '@/features/planner/date-plans';
import { inHours, type Hours } from '@/features/planner/events';
import type { Night } from '@/features/sleep/sleep';
import { useCalendar } from '@/shared/hooks/useCalendar';

type Props = { date: string; entry?: Entry; plan?: DatePlan; hours?: Hours; night?: Night };

/** One line about the selected day. */
export default function DayCaption({ date, entry, plan, hours, night }: Props) {
  const calendar = useCalendar();
  return (
    <div className="caption-strip" aria-live="polite">
      <strong>{calendar.full(date)}</strong>
      <span className="caption-jalali">{calendar.other(date)}</span>
      {entry ? (
        <>
          <span className={`swatch swatch-${entry.mood}`} />
          <span>{moodLabel(entry.mood)}</span>
          {entry.tags.map(tag => <span key={tag} className="caption-tag">{tagLabel(tag)}</span>)}
          {entry.note && <span className="caption-muted">— {entry.note}</span>}
        </>
      ) : <span className="caption-muted">No mood logged.</span>}
      {plan && <span className="caption-date">♥ Date with <bdi>{plan.person}</bdi></span>}
      {hours && (
        <span className="caption-muted">{inHours(hours.serious)}h serious · {inHours(hours.fun)}h fun</span>
      )}
      {night && <span className="caption-muted">{inHours(night.minutes)}h sleep</span>}
    </div>
  );
}
