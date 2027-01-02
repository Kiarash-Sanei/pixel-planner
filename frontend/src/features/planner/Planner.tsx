'use client';

import { useState } from 'react';
import SleepRow from '@/features/sleep/SleepRow';
import { fetchTasks, markTaskDone, type Task } from '@/features/tasks/tasks';
import { useCalendar } from '@/shared/hooks/useCalendar';
import { useLive } from '@/shared/hooks/useLive';
import { errorText } from '@/shared/lib/api';
import { Heart } from '@/shared/ui/icons';
import { useNotices } from '@/shared/ui/Notices';
import DateCard from './DateCard';
import EventDialog from './EventDialog';
import { DAY, KINDS, addMinutes, createEvent, currentMinute, inHours, type EventInput, type Kind, type PlanEvent } from './events';
import { layOut } from './layout';
import TaskTray from './TaskTray';
import Timeline from './Timeline';
import { useDayPlan } from './useDayPlan';

type Editor = { event: PlanEvent | null; initial: EventInput };

/** One day's plan: hours, date, timeline and the event form. Give it `key={date}`. */
export default function Planner({ date, isToday, isFuture }: { date: string; isToday: boolean; isFuture: boolean }) {
  const calendar = useCalendar();
  const { notify, offer } = useNotices();
  const { data: tasks, load: loadTasks } = useLive(fetchTasks);
  const { events, night, datePlan, setDatePlan, failure, load, setTimes, toggleDone } = useDayPlan(date);
  const [editor, setEditor] = useState<Editor | null>(null);
  const isPast = !isToday && !isFuture;
  const at = (minutes: number) => addMinutes(`${date}T00:00`, minutes);

  const blank = (start: number, end: number): EventInput => ({ title: '', description: '', location: '', kind: 'serious', part_of_date: false,
    starts_at: at(start), ends_at: at(end), repeat: '', every: 1, weekdays: [], repeat_until: null, task: null });
  const openNew = (start: number, end: number, change: Partial<EventInput> = {}) =>
    setEditor({ event: null, initial: { ...blank(start, end), ...change } });
  const openFree = (change: Partial<EventInput> = {}) => {
    const start = freeHour(blocks, isToday ? currentMinute() : 9 * 60);
    openNew(start, start + 60, change);
  };
  const openEvent = (event: PlanEvent, change: Partial<EventInput> = {}) => {
    const { id, occurrence, done, task_name, task_done, ...input } = event;
    setEditor({ event, initial: { ...input, ...change } });
  };

  const dropTask = async (id: number, start: number) => {
    const task = tasks?.find(found => found.id === id);
    if (!task) return;
    try {
      await createEvent({ ...blank(start, start + 60), title: task.name, task: id });
      notify('Event added');
    } catch (error) {
      notify(errorText(error), 6000);
    }
    load();
  };

  const finishTask = async (id: number, done: boolean) => {
    try {
      await markTaskDone(id, done);
    } finally {
      await Promise.all([loadTasks(), load()]);
    }
  };

  // A repeating event may be one of many steps, so only a single one suggests that the task is done.
  const toggle = async (event: PlanEvent) => {
    const saved = await toggleDone(event);
    if (saved && !event.done && event.task && !event.task_done && !event.repeat) {
      offer(`Is “${event.task_name}” done too?`, 'Finish task', () => finishTask(event.task!, true), 'Task done');
    }
  };

  const blocks = layOut(events ?? [], date);

  const minutes = (kind: Kind, onlyDone: boolean) => blocks
    .filter(({ event }) => event.kind === kind && (event.done || !onlyDone))
    .reduce((sum, { start, end }) => sum + end - start, 0);

  return (
    <section className="panel" aria-labelledby="plan-heading">
      <div className="chart-head">
        <h2 id="plan-heading" className="plan-title">Plan for {calendar.day(date)}</h2>
        <button type="button" className="btn-soft" onClick={() => openFree()}>+ New event</button>
      </div>

      <div className="hours-row">
        {(Object.keys(KINDS) as Kind[]).map(kind => (
          <span key={kind} className={`hours-${kind}`}>
            <strong>{KINDS[kind]}</strong> {inHours(minutes(kind, true))}h done of {inHours(minutes(kind, false))}h
          </span>
        ))}
      </div>
      {events && !isFuture && <SleepRow date={date} night={night} onChange={load} />}

      {events ? (
        <DateCard date={date} plan={datePlan} onChange={setDatePlan} events={events.filter(event => event.part_of_date)}
          onAddEvent={() => openNew(19 * 60, 21 * 60, { part_of_date: true, kind: 'fun' })} onOpenEvent={openEvent} />
      ) : (
        // Holds the card's place, so the timeline doesn't move once the day arrives.
        <button type="button" className="btn-soft-sm date-start" disabled><Heart /> Make this a date</button>
      )}

      {failure && (
        <p className="form-error" role="alert">{failure} <button type="button" className="mini-link" onClick={load}>Try again</button></p>
      )}

      {tasks && !isPast && (
        <TaskTray date={date} isToday={isToday} tasks={tasks} onPlan={(task: Task) => openFree({ title: task.name, task: task.id })}
          onFinish={task => finishTask(task.id, true).catch(error => notify(errorText(error), 6000))} />
      )}

      <Timeline date={date} isToday={isToday} loading={!events} blocks={blocks} onCreate={openNew} onOpen={openEvent} onToggleDone={toggle} onDropTask={dropTask}
        // Let the form ask whether to change one event or the series.
        onMove={(event, times) => (event.repeat ? openEvent(event, times) : setTimes(event, times))} />

      {editor && (
        <EventDialog event={editor.event} initial={editor.initial} onDate={datePlan !== null} tasks={tasks ?? []} onClose={() => setEditor(null)}
          onDone={message => {
            setEditor(null);
            notify(message);
            load();
          }} />
      )}
    </section>
  );
}

/** The first full hour from `from` on without an event, or simply the next one if the day is full. */
function freeHour(blocks: { start: number; end: number }[], from: number) {
  const first = Math.min(DAY - 60, Math.ceil(from / 60) * 60);
  for (let start = first; start <= DAY - 60; start += 30) {
    if (!blocks.some(block => block.start < start + 60 && block.end > start)) return start;
  }
  return first;
}
