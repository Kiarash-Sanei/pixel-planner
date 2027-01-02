'use client';

import { useState, type FormEvent } from 'react';
import { useRequest } from '@/shared/hooks/useRequest';
import ConfirmButton from '@/shared/ui/ConfirmButton';
import Dialog from '@/shared/ui/Dialog';
import FormError from '@/shared/ui/FormError';
import { createHabit, deleteHabit, renameHabit, type Habit } from './habits';

type Props = {
  /** The habit being edited, or null for a new one. */
  habit: Habit | null;
  onClose: () => void;
  onDone: (message: string) => void;
};

export default function HabitDialog({ habit, onClose, onDone }: Props) {
  const [name, setName] = useState(habit?.name ?? '');
  const { busy, error, run } = useRequest();
  const submit = (event: FormEvent) => {
    event.preventDefault();
    run(async () => {
      await (habit ? renameHabit(habit.id, name) : createHabit(name));
      onDone(habit ? 'Habit updated' : 'Habit added');
    });
  };

  return (
    <Dialog title={habit ? 'Edit habit' : 'New habit'} onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <label>Habit name
          <input type="text" dir="auto" required maxLength={100} autoFocus value={name} onChange={e => setName(e.target.value)} />
        </label>
        <FormError>{error}</FormError>
        <div className="logger-footer">
          <button type="submit" className="btn-primary" disabled={busy}>Save</button>
          {habit && (
            <ConfirmButton label="Delete" confirmLabel="Delete with all its days?" disabled={busy} onConfirm={() => run(async () => {
              await deleteHabit(habit.id);
              onDone('Habit deleted');
            })} />
          )}
        </div>
      </form>
    </Dialog>
  );
}
