import { ImageResponse } from 'next/og';
import { SITE } from '@/shared/lib/site';
import { THEME } from '@/shared/lib/theme';
import { Pixels } from '@/shared/ui/pixels';

export const size = { width: 1200, height: 630 };
export const contentType = 'image/png';
export const alt = 'Pixel Planner: a year of days, each colored by its mood';

// A made-up month and a half. Never real data: this picture is public.
const DAYS = [
  [4, 3, 5, 4, 2, 5, 4],
  [2, 5, 4, 3, 4, 5, 5],
  [1, 4, 3, 4, 5, 4, 3],
  [3, 4, 2, 1, 3, 4, 5],
  [4, 5, 4, 3, 4, 5, 4],
  [5, 3, 4, 0, 0, 0, 0],
];

/** The preview shown when someone shares the site's address. */
export default function OpenGraphImage() {
  return new ImageResponse(
    <div style={{ width: '100%', height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: 72, background: THEME.bg, color: THEME.ink }}>
      <div style={{ display: 'flex', flexDirection: 'column', width: 450 }}>
        <div style={{ fontSize: 84, letterSpacing: -3 }}>{SITE.name}</div>
        <div style={{ marginTop: 20, fontSize: 36, lineHeight: 1.4, color: THEME.muted }}>{SITE.tagline}</div>
      </div>
      <div style={{ display: 'flex', padding: 34, borderRadius: 32, border: `2px solid ${THEME.line}`, background: THEME.surface }}>
        <Pixels rows={DAYS} size={58} gap={12} />
      </div>
    </div>,
    size,
  );
}
