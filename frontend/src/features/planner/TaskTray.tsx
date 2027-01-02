import { useState } from 'react';
import type { Task } from '@/features/tasks/tasks';
import { useCalendar } from '@/shared/hooks/useCalendar';
import DoneButton from '@/shared/ui/DoneButton';

/** What a dragged task is called in the drag's data. */
export const TASK_DRAG = 'application/x-pixel-task';

type Props = { date: string; isToday: boolean; tasks: Task[]; onPlan: (task: Task) => void; onFinish: (task: Task) => Promise<unknown> };

/** Tasks due on the day, and on request every task that can start. Drag one onto the timeline to make time for it. */
export default function TaskTray({ date, isToday, tasks, onPlan, onFinish }: Props) {
  const calendar = useCalendar();
  const [all, setAll] = useState(false);
  const [busy, setBusy] = useState(false);
  const open = tasks.filter(task => !task.done);
  const due = open.filter(task => task.due && (task.due === date || (isToday && task.due < date)));
  const others = open.filter(task => !due.includes(task) && !task.waiting);
  const shown = all ? [...due, ...others] : due;
  if (!due.length && !others.length) return null;

  const finish = async (task: Task) => {
    setBusy(true);
    await onFinish(task);
    setBusy(false);
  };

  return (
    <section className="task-tray" aria-labelledby="tray-heading">
      <div className="tray-head">
        <h3 id="tray-heading">{due.length ? `${due.length} ${due.length === 1 ? 'task' : 'tasks'} due` : 'No tasks due'}</h3>
        {others.length > 0 && (
          <button type="button" className="mini-link" aria-expanded={all} onClick={() => setAll(!all)}>{all ? 'Show only due tasks' : 'Show other tasks'}</button>
        )}
      </div>
      {shown.length > 0 && (
        <ul>
          {shown.map(task => (
            <li key={task.id} draggable onDragStart={event => {
              event.dataTransfer.setData(TASK_DRAG, String(task.id));
              event.dataTransfer.effectAllowed = 'copy';
            }}>
              <DoneButton name={task.name} done={false} disabled={busy || task.waiting} onToggle={() => finish(task)} />
              <span className="tray-name">
                <bdi>{task.name}</bdi>
                {task.due && task.due < date && <small className="late"> was due {calendar.day(task.due)}</small>}
                {task.waiting && <small> waits for another task</small>}
              </span>
              <button type="button" className="mini-link" onClick={() => onPlan(task)}>Plan it</button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
