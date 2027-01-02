'use client';

import Link from 'next/link';
import { useCallback, useState } from 'react';
import { RichView } from '@/features/diary/RichText';
import type { Entry } from '@/features/moods/entries';
import { moodLabel, tagLabel } from '@/features/moods/moods';
import type { DatePlan } from '@/features/planner/date-plans';
import type { PlanEvent } from '@/features/planner/events';
import { useCalendar } from '@/shared/hooks/useCalendar';
import { useLive } from '@/shared/hooks/useLive';
import { api } from '@/shared/lib/api';

type Memory = { date: string; years_ago: number; mood: Entry | null; events: PlanEvent[]; diary: string; date_plan: DatePlan | null };

/** The same day in earlier years. Nothing until there is one. */
export default function EarlierYears({ date }: { date: string }) {
  const { name } = useCalendar(); // Decides which days count as the same.
  const { data } = useLive(useCallback(async () => (await api<{ years: Memory[] }>('GET', `memories/${date}/`)).years, [date, name]));
  return data && data.length > 0 && (
    <section className="panel" aria-labelledby="years-heading">
      <h2 id="years-heading" className="plan-title">On this day</h2>
      <ul className="memory-list">{data.map(memory => <MemoryCard key={memory.date} memory={memory} />)}</ul>
    </section>
  );
}

function MemoryCard({ memory }: { memory: Memory }) {
  const { date, years_ago: ago, mood, events, diary, date_plan: plan } = memory;
  const { year } = useCalendar().parts(date);
  const [reading, setReading] = useState(false);
  return (
    <li>
      <h3><Link href={`/${date}/`}>{year}</Link> <small>{ago} {ago === 1 ? 'year' : 'years'} ago</small></h3>
      {mood && (
        <p><span className={`swatch swatch-${mood.mood}`} /> {moodLabel(mood.mood)}{mood.tags.length > 0 && ` · ${mood.tags.map(tagLabel).join(', ')}`}
          {mood.note && <> · <bdi>{mood.note}</bdi></>}</p>
      )}
      {plan && <p className="caption-date">♥ <bdi>{plan.person}</bdi></p>}
      {events.length > 0 && (
        <ul>{events.map(event => <li key={event.id}>{event.starts_at.slice(11)} <bdi>{event.title || '(No title)'}</bdi></li>)}</ul>
      )}
      {diary && <button type="button" className="mini-link" aria-expanded={reading} onClick={() => setReading(!reading)}>{reading ? 'Hide diary' : 'Read diary'}</button>}
      {reading && <RichView html={diary} />}
    </li>
  );
}
