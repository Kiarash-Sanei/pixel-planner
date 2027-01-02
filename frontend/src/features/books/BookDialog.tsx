'use client';

import { useState, type FormEvent } from 'react';
import { useRequest } from '@/shared/hooks/useRequest';
import ConfirmButton from '@/shared/ui/ConfirmButton';
import DateField from '@/shared/ui/DateField';
import Dialog from '@/shared/ui/Dialog';
import FormError from '@/shared/ui/FormError';
import { createBook, deleteBook, updateBook, type Book } from './books';

type Props = {
  /** The book being edited, or null for a new one. */
  book: Book | null;
  onClose: () => void;
  onDone: (message: string) => void;
};

export default function BookDialog({ book, onClose, onDone }: Props) {
  const [name, setName] = useState(book?.name ?? '');
  const [pages, setPages] = useState(book ? String(book.pages) : '');
  const [target, setTarget] = useState(book?.target ?? '');
  const { busy, error, run } = useRequest();

  const submit = (event: FormEvent) => {
    event.preventDefault();
    const input = { name, pages: Number(pages), target: target || null };
    run(async () => {
      await (book ? updateBook(book.id, input) : createBook(input));
      onDone(book ? 'Book updated' : 'Book added');
    });
  };

  return (
    <Dialog title={book ? 'Edit book' : 'New book'} onClose={onClose}>
      <form className="form" onSubmit={submit}>
        <label>Book name
          <input type="text" dir="auto" required maxLength={200} autoFocus value={name} onChange={e => setName(e.target.value)} />
        </label>
        <label>Number of pages
          <input type="number" inputMode="numeric" required min={Math.max(1, book?.page ?? 1)} max={100000} value={pages}
            onChange={e => setPages(e.target.value)} />
        </label>
        <DateField optional label="Finish by (optional)" value={target} onChange={setTarget} />
        <FormError>{error}</FormError>
        <div className="logger-footer">
          <button type="submit" className="btn-primary" disabled={busy}>Save</button>
          {book && (
            <ConfirmButton label="Delete" confirmLabel="Delete with its progress?" disabled={busy} onConfirm={() => run(async () => {
              await deleteBook(book.id);
              onDone('Book deleted');
            })} />
          )}
        </div>
      </form>
    </Dialog>
  );
}
