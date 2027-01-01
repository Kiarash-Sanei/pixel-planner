'use client';

import { useState } from 'react';
import { useLive } from '@/shared/hooks/useLive';
import { useToday } from '@/shared/hooks/useToday';
import { useNotices } from '@/shared/ui/Notices';
import BookCard from './BookCard';
import BookDialog from './BookDialog';
import { fetchBooks, type Book } from './books';

/** Books being read, then the finished ones. */
export default function BooksPage() {
  const today = useToday();
  const { notify } = useNotices();
  const { data: books, failure, load } = useLive(fetchBooks);
  const [editor, setEditor] = useState<{ book: Book | null } | null>(null);

  const groups = [
    { title: 'Reading', books: books?.filter(book => !book.finished) ?? [] },
    { title: 'Finished', books: books?.filter(book => book.finished) ?? [] },
  ];

  return today && (
    <section className="panel" aria-labelledby="books-heading">
      <div className="chart-head">
        <h1 id="books-heading" className="plan-title">Books</h1>
        <button type="button" className="btn-soft" onClick={() => setEditor({ book: null })}>+ New book</button>
      </div>
      {failure && (
        <p className="form-error" role="alert">{failure} <button type="button" className="mini-link" onClick={load}>Try again</button></p>
      )}
      {!books && !failure && <p className="chart-hint" role="status">Loading…</p>}
      {books?.length === 0 && <p className="chart-hint">No books yet. Add one, then save the page you reached each day.</p>}
      {groups.map(group => group.books.length > 0 && (
        <section key={group.title} className="book-group" aria-labelledby={`books-${group.title}`}>
          <h2 id={`books-${group.title}`}>{group.title} <span className="legend-count">{group.books.length}</span></h2>
          <ul className="book-list">
            {group.books.map(book => (
              <BookCard key={book.id} book={book} today={today} onEdit={() => setEditor({ book })} onChange={load} />
            ))}
          </ul>
        </section>
      ))}
      {editor && (
        <BookDialog book={editor.book} onClose={() => setEditor(null)}
          onDone={message => {
            setEditor(null);
            notify(message);
            load();
          }} />
      )}
    </section>
  );
}
