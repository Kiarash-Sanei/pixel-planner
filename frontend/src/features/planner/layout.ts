import { DAY, minutesBetween, type PlanEvent } from './events';

export type Block = { event: PlanEvent; start: number; end: number; column: number; columns: number };

const MIN_SHOWN = 25; // Short events are drawn at least this tall, so they collide sooner.

/** Clip events to one day and put overlapping ones side by side. */
export function layOut(events: PlanEvent[], date: string): Block[] {
  const midnight = `${date}T00:00`;
  const blocks = events.map(event => ({
    event,
    start: Math.max(0, minutesBetween(midnight, event.starts_at)),
    end: Math.min(DAY, minutesBetween(midnight, event.ends_at)),
    column: 0,
    columns: 1,
  })).sort((a, b) => a.start - b.start || b.end - a.end);

  let group: Block[] = [];
  let columnEnds: number[] = [];
  const close = () => {
    for (const block of group) block.columns = columnEnds.length;
    group = [];
    columnEnds = [];
  };
  for (const block of blocks) {
    if (columnEnds.every(end => end <= block.start)) close();
    const free = columnEnds.findIndex(end => end <= block.start);
    block.column = free === -1 ? columnEnds.length : free;
    columnEnds[block.column] = Math.max(block.end, block.start + MIN_SHOWN);
    group.push(block);
  }
  close();
  return blocks;
}
