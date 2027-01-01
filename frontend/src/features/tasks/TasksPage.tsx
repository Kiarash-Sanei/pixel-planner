'use client';

import { useState } from 'react';
import { useLive } from '@/shared/hooks/useLive';
import { useToday } from '@/shared/hooks/useToday';
import { errorText } from '@/shared/lib/api';
import { formatDay, parts, toDate } from '@/shared/lib/dates';
import { formatJalali } from '@/shared/lib/jalali';
import DoneButton from '@/shared/ui/DoneButton';
import { useNotices } from '@/shared/ui/Notices';
import TaskDialog from './TaskDialog';
import { fetchTasks, markTaskDone, type Task } from './tasks';

const COLUMNS = [
  { title: 'Ready', empty: 'Nothing to start right now.', has: (task: Task) => !task.done && !task.waiting },
  { title: 'Waiting', empty: 'No task is waiting for another.', has: (task: Task) => task.waiting },
  { title: 'Done', empty: 'Nothing done yet.', has: (task: Task) => task.done },
];

/** The task board. Tasks belong to no day; what they wait for decides their column. */
export default function TasksPage() {
  const today = useToday();
  const { notify } = useNotices();
  const { data: tasks, failure, load } = useLive(fetchTasks);
  const [editor, setEditor] = useState<{ task: Task | null } | null>(null);
  const [saving, setSaving] = useState<number | null>(null);

  const toggle = async (task: Task) => {
    setSaving(task.id);
    try {
      await markTaskDone(task.id, !task.done);
    } catch (error) {
      notify(errorText(error), 6000);
    }
    await load();
    setSaving(null);
  };

  return today && (
    <section className="panel" aria-labelledby="tasks-heading">
      <div className="chart-head">
        <h1 id="tasks-heading" className="plan-title">Tasks</h1>
        <button type="button" className="btn-soft" disabled={!tasks} onClick={() => setEditor({ task: null })}>+ New task</button>
      </div>
      {failure && (
        <p className="form-error" role="alert">{failure} <button type="button" className="mini-link" onClick={load}>Try again</button></p>
      )}
      {!tasks ? !failure && <p className="chart-hint" role="status">Loading…</p> : (
        <div className="task-board">
          {COLUMNS.map(({ title, empty, has }) => {
            const found = tasks.filter(has);
            return (
              <section key={title} className="task-column" aria-labelledby={`tasks-${title}`}>
                <h2 id={`tasks-${title}`}>{title} <span className="legend-count">{found.length}</span></h2>
                {found.length === 0 && <p className="chart-hint">{empty}</p>}
                <ul>
                  {found.map(task => (
                    <TaskCard key={task.id} task={task} tasks={tasks} today={today} busy={saving !== null}
                      onToggle={() => toggle(task)} onOpen={() => setEditor({ task })} />
                  ))}
                </ul>
              </section>
            );
          })}
        </div>
      )}
      {editor && tasks && (
        <TaskDialog task={editor.task} tasks={tasks} onClose={() => setEditor(null)}
          onDone={message => {
            setEditor(null);
            notify(message);
            load();
          }} />
      )}
    </section>
  );
}

type CardProps = { task: Task; tasks: Task[]; today: string; busy: boolean; onToggle: () => void; onOpen: () => void };

function TaskCard({ task, tasks, today, busy, onToggle, onOpen }: CardProps) {
  const blockers = tasks.filter(other => !other.done && task.waits_for.includes(other.id));
  return (
    <li className={task.done ? 'task-card done' : 'task-card'}>
      <DoneButton name={task.name} done={task.done} disabled={busy || task.waiting} onToggle={onToggle} />
      <div>
        <button type="button" className="task-name" onClick={onOpen}><bdi>{task.name}</bdi></button>
        {task.due && <Due date={task.due} today={today} done={task.done} />}
        {task.waiting && (
          <p className="task-note">Waits for {blockers.map((other, i) => <span key={other.id}>{i > 0 && ', '}<bdi>{other.name}</bdi></span>)}</p>
        )}
      </div>
    </li>
  );
}

function Due({ date, today, done }: { date: string; today: string; done: boolean }) {
  const late = !done && date < today;
  const { year } = parts(date);
  const day = date === today ? 'today' : `${formatDay(toDate(date))}${year === parts(today).year ? '' : `, ${year}`}`;
  return (
    <p className={late ? 'task-note late' : 'task-note'}>{late ? 'Was due' : 'Due'} {day} · {formatJalali(date)}</p>
  );
}
