import { streak, yearStats, type Entries } from '@/features/moods/entries';
import { MOODS } from '@/features/moods/moods';
import { inHours, sumHours, type Hours } from '@/features/planner/events';
import type { Night } from '@/features/sleep/sleep';
import type { Calendar } from '@/shared/lib/calendars';
import { THEME } from '@/shared/lib/theme';

const { ink, muted } = THEME;

/** Year poster. Colors, hours and totals only: notes, tags and titles must never be drawn. */
export function yearPoster(calendar: Calendar, entries: Entries, hours: Record<string, Hours>, sleep: Record<string, Night>, year: number, today: string): Promise<Blob | null> {
  const width = 1080;
  const height = 1888;
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext('2d');
  if (!ctx) return Promise.resolve(null);

  const font = (weight: number, size: number) => `${weight} ${size}px system-ui, -apple-system, sans-serif`;
  const box = (x: number, y: number, w: number, h: number, radius: number, color: string) => {
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, radius);
    ctx.fill();
  };
  const text = (value: string, x: number, y: number, style: string, color: string, align: CanvasTextAlign = 'left') => {
    ctx.font = style;
    ctx.fillStyle = color;
    ctx.textAlign = align;
    ctx.fillText(value, x, y);
  };

  const card = 56;
  const left = card * 2;
  ctx.fillStyle = THEME.bg;
  ctx.fillRect(0, 0, width, height);
  box(card, card, width - card * 2, height - card * 2, 28, THEME.surface);
  ctx.strokeStyle = THEME.line;
  ctx.lineWidth = 3;
  ctx.stroke();

  text(`Pixel · ${year}`, left, card + 86, font(600, 44), ink);
  text('A year of moods', left, card + 124, font(400, 22), muted);

  const cell = { w: 58, h: 40, gapX: 11, gapY: 5 };
  const gridX = card + 94;
  const gridY = card + 180;
  calendar.months.forEach((month, i) =>
    text(month.slice(0, 3), gridX + i * (cell.w + cell.gapX) + cell.w / 2, gridY - 16, font(600, 18), muted, 'center'));

  for (let day = 1; day <= 31; day++) {
    const y = gridY + (day - 1) * (cell.h + cell.gapY);
    if (day === 1 || day % 5 === 0 || day === 31) {
      text(String(day), gridX - 14, y + 26, font(500, 16), muted, 'right');
    }
    for (let month = 1; month <= 12; month++) {
      if (day > calendar.daysInMonth(year, month)) continue;
      const key = calendar.toKey(year, month, day);
      const entry = entries[key];
      const color = entry ? MOODS[entry.mood - 1].color : key > today ? THEME.futureCell : THEME.emptyCell;
      box(gridX + (month - 1) * (cell.w + cell.gapX), y, cell.w, cell.h, 6, color);
      // Done hours: serious on the left, fun on the right. Sleep below them.
      const cellX = gridX + (month - 1) * (cell.w + cell.gapX);
      const cellInk = entry ? MOODS[entry.mood - 1].ink : ink;
      const done = hours[key];
      const night = sleep[key];
      if (done?.serious) text(inHours(done.serious), cellX + 5, y + 18, font(600, 14), cellInk);
      if (done?.fun) text(inHours(done.fun), cellX + cell.w - 5, y + 18, font(600, 14), cellInk, 'right');
      if (night) text(inHours(night.minutes), cellX + cell.w / 2, y + 34, font(400, 14), cellInk, 'center');
    }
  }

  const footY = gridY + 31 * (cell.h + cell.gapY) + 24;
  let x = left;
  for (const { label, color } of MOODS) {
    box(x, footY, 20, 20, 5, color);
    text(label, x + 28, footY + 16, font(500, 18), ink);
    x += 68 + ctx.measureText(label).width;
  }
  const { logged, average } = yearStats(entries, calendar.toKey(year, 1, 1), calendar.toKey(year + 1, 1, 1));
  text(`Logged: ${logged}   ·   Avg: ${average}   ·   Streak: ${streak(entries, today)}`,
    left, footY + 54, font(500, 21), muted);
  const total = sumHours(hours);
  text(`Hours done: ${inHours(total.serious)} serious   ·   ${inHours(total.fun)} fun   (in each day: serious left, fun right)`,
    left, footY + 88, font(500, 21), muted);
  const nights = Object.values(sleep);
  const slept = nights.length ? inHours(nights.reduce((sum, night) => sum + night.minutes, 0) / nights.length) : '-';
  text(`Hours of sleep: ${slept} on average   ·   Nights: ${nights.length}   (in each day: below the others)`,
    left, footY + 122, font(500, 21), muted);

  return new Promise(resolve => canvas.toBlob(resolve, 'image/png'));
}
