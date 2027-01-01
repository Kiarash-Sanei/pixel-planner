'use client';

import { useState, type FormEvent } from 'react';
import { useRequest } from '@/shared/hooks/useRequest';
import ConfirmButton from '@/shared/ui/ConfirmButton';
import Dialog from '@/shared/ui/Dialog';
import FormError from '@/shared/ui/FormError';
import { createTask, deleteTask, updateTask, type Task, type TaskInput } from './tasks';

type Props = {
  /** The task being edited, or null for a new one. */
  task: Task | null;
  tasks: Task[];
  onClose: () => void;
  onDone: (message: string) => void;
};

export default function TaskDialog({ task, tasks, onClose, onDone }: Props) {
  const [form, setForm] = useState<TaskInput>(() => ({ name: task?.name ?? '', due: task?.due ?? null, waits_for: task?.waits_for ?? [] }));
  const { busy, error, run } = useRequest();
  const set = (change: Partial<TaskInput>) => setForm(current => ({ ...current, ...change }));
  // Done tasks are only worth showing if this one already waits for them.
  const choices = tasks.filter(other => other.id !== task?.id && (!other.done || task?.waits_for.includes(other.id)));

  const submit = (event: FormEvent) => {
    event.preventDefault();
    run(async () => {
      await (task ? updateTask(task.id, form) : createTask(form));
      onDone(task ? 'Task updated' : 'Task added');
    });
  };

  return (
    <Dialog title={task ? 'Edit task' : 'New task'} onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <label>Task
          <input type="text" dir="auto" required maxLength={200} autoFocus value={form.name} onChange={e => set({ name: e.target.value })} />
        </label>
        <label>Due (optional)
          <input type="date" min="1970-01-01" max="2100-12-31" value={form.due ?? ''} onChange={e => set({ due: e.target.value || null })} />
        </label>
        {choices.length > 0 && (
          <fieldset>
            <legend>Waits for</legend>
            <div className="task-choices">
              {choices.map(other => (
                <label key={other.id} className="check-row">
                  <input type="checkbox" checked={form.waits_for.includes(other.id)}
                    onChange={e => set({ waits_for: e.target.checked ? [...form.waits_for, other.id] : form.waits_for.filter(id => id !== other.id) })} />
                  <bdi>{other.name}</bdi>{other.done && ' ✓'}
                </label>
              ))}
            </div>
          </fieldset>
        )}
        <FormError>{error}</FormError>
        <div className="logger-footer">
          <button type="submit" className="btn-primary" disabled={busy}>Save</button>
          {task && (
            <ConfirmButton label="Delete" confirmLabel="Tap again to delete" disabled={busy} onConfirm={() => run(async () => {
              await deleteTask(task.id);
              onDone('Task deleted');
            })} />
          )}
        </div>
      </form>
    </Dialog>
  );
}
