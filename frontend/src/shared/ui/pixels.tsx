import { MOODS } from '@/features/moods/moods';
import { THEME } from '@/shared/lib/theme';

/** Moods of the nine pixels in the logo. `app/icon.svg` draws the same ones. */
export const LOGO = [[4, 3, 5], [2, 5, 4], [1, 4, 3]];

/** A grid of mood-colored pixels for generated images. 0 is an empty day. */
export function Pixels({ rows, size, gap }: { rows: number[][]; size: number; gap: number }) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap }}>
      {rows.map((row, y) => (
        <div key={y} style={{ display: 'flex', gap }}>
          {row.map((mood, x) => (
            <div key={x} style={{ width: size, height: size, borderRadius: size / 4, background: mood ? MOODS[mood - 1].color : THEME.emptyCell }} />
          ))}
        </div>
      ))}
    </div>
  );
}

/** The logo as a full square. Phones cut the corners themselves. */
export function AppIcon({ size }: { size: number }) {
  return (
    <div style={{ width: '100%', height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', background: THEME.surface }}>
      <Pixels rows={LOGO} size={size * 0.18} gap={size * 0.045} />
    </div>
  );
}
