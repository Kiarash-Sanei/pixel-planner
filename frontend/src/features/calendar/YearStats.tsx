import type { yearStats } from '@/features/moods/entries';
import { MOODS, tagLabel } from '@/features/moods/moods';
import { inHours, sumHours, type Hours } from '@/features/planner/events';

type Props = { stats: ReturnType<typeof yearStats>; streak: number; hours: Record<string, Hours> };

/** The year in numbers, and a bar showing how its moods are spread. */
export default function YearStats({ stats, streak, hours }: Props) {
  const total = sumHours(hours);
  return (
    <>
      <div className="stats-strip">
        <Stat value={stats.logged} label="Logged" />
        <Stat value={streak} label="Day streak" />
        <Stat value={stats.average} label="Average" />
        <Stat value={stats.topTag ? tagLabel(stats.topTag) : '—'} label="Top tag" small />
        <Stat value={`${inHours(total.serious)}h`} label="Serious done" />
        <Stat value={`${inHours(total.fun)}h`} label="Fun done" />
      </div>

      <div className="dist-bar" aria-hidden="true">
        {MOODS.filter(({ value }) => stats.counts[value]).map(({ value }) => (
          <div key={value} className="dist-seg" data-mood={value} style={{ flexGrow: stats.counts[value] }} />
        ))}
      </div>
    </>
  );
}

function Stat({ value, label, small }: { value: string | number; label: string; small?: boolean }) {
  return (
    <div className="stat-box">
      <span className={small ? 'stat-num stat-top' : 'stat-num'}>{value}</span>
      <span className="stat-label">{label}</span>
    </div>
  );
}
