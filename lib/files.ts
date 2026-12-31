import { MONTHS, daysInMonth, toKey } from './dates';
import { streak, yearStats, type Entries } from './entries';
import { inHours, type Hours } from './events';
import { MOODS } from './moods';

export const backupJson = (entries: Entries) =>
  JSON.stringify({ app: 'mood-pixels', schema: 1, exportedAt: new Date().toISOString(), entries }, null, 2);

export function download(blob: Blob, name: string) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/** Year poster. Colors, hours and totals only: notes, tags and titles must never be drawn. */
export function yearPoster(entries: Entries, hours: Record<string, Hours>, year: number, today: string): Promise<Blob | null> {
  const width = 1080;
  const height = 1420;
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext('2d');
  if (!ctx) return Promise.resolve(null);

  const ink = '#ecebe3';
  const muted = '#a3aca4';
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
  ctx.fillStyle = '#141815';
  ctx.fillRect(0, 0, width, height);
  box(card, card, width - card * 2, height - card * 2, 28, '#1c211d');
  ctx.strokeStyle = '#323a34';
  ctx.lineWidth = 3;
  ctx.stroke();

  text(`Mood Pixels · ${year}`, left, card + 86, font(600, 44), ink);
  text('A year of moods', left, card + 124, font(400, 22), muted);

  const cell = { w: 58, h: 26, gapX: 11, gapY: 5 };
  const gridX = card + 94;
  const gridY = card + 180;
  MONTHS.forEach((month, i) =>
    text(month, gridX + i * (cell.w + cell.gapX) + cell.w / 2, gridY - 16, font(600, 18), muted, 'center'));

  for (let day = 1; day <= 31; day++) {
    const y = gridY + (day - 1) * (cell.h + cell.gapY);
    if (day === 1 || day % 5 === 0 || day === 31) {
      text(String(day), gridX - 14, y + cell.h - 6, font(500, 16), muted, 'right');
    }
    for (let month = 1; month <= 12; month++) {
      if (day > daysInMonth(year, month)) continue;
      const key = toKey(year, month, day);
      const entry = entries[key];
      const color = entry ? MOODS[entry.mood - 1].color : key > today ? '#212722' : '#2a312c';
      box(gridX + (month - 1) * (cell.w + cell.gapX), y, cell.w, cell.h, 6, color);
      const done = hours[key];
      if (!done) continue;
      // Done hours: serious on the left, fun on the right.
      const cellX = gridX + (month - 1) * (cell.w + cell.gapX);
      const cellInk = entry ? MOODS[entry.mood - 1].ink : ink;
      if (done.serious) text(inHours(done.serious), cellX + 5, y + 18, font(600, 14), cellInk);
      if (done.fun) text(inHours(done.fun), cellX + cell.w - 5, y + 18, font(600, 14), cellInk, 'right');
    }
  }

  const footY = gridY + 31 * (cell.h + cell.gapY) + 24;
  let x = left;
  for (const { label, color } of MOODS) {
    box(x, footY, 20, 20, 5, color);
    text(label, x + 28, footY + 16, font(500, 18), ink);
    x += 68 + ctx.measureText(label).width;
  }
  const { logged, average } = yearStats(entries, year);
  text(`Logged: ${logged}   ·   Avg: ${average}   ·   Streak: ${streak(entries, today)}`,
    left, footY + 54, font(500, 21), muted);
  const total = Object.values(hours).reduce((sum, day) => ({ serious: sum.serious + day.serious, fun: sum.fun + day.fun }), { serious: 0, fun: 0 });
  text(`Hours done: ${inHours(total.serious)} serious   ·   ${inHours(total.fun)} fun   (in each day: serious left, fun right)`,
    left, footY + 88, font(500, 21), muted);

  return new Promise(resolve => canvas.toBlob(resolve, 'image/png'));
}
