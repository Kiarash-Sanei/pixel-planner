import { api } from '@/shared/lib/api';

/** `target` is the day to finish it by. */
export type BookInput = { name: string; pages: number; target: string | null };
/** The page reached by the end of a day, and how many were read since the day before it. */
export type ReadingDay = { date: string; page: number; read: number };
export type Book = BookInput & { id: number; page: number; finished: boolean; days: ReadingDay[];
  /** From the last two weeks, once there are enough days to tell. */
  pace: { per_day: number; finish: string } | null;
  /** Pages a day to reach the target. */
  needed_per_day: number | null;
};

export const fetchBooks = async () => (await api<{ books: Book[] }>('GET', 'books/')).books;
export const createBook = (input: BookInput) => api<Book>('POST', 'books/', input);
export const updateBook = (id: number, input: BookInput) => api<Book>('PUT', `books/${id}/`, input);
export const deleteBook = (id: number) => api('DELETE', `books/${id}/`);
export const logReading = (id: number, date: string, page: number) => api<Book>('PUT', `books/${id}/days/${date}/`, { page });
export const removeReading = (id: number, date: string) => api<Book>('DELETE', `books/${id}/days/${date}/`);
