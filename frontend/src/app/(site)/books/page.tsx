import type { Metadata } from 'next';
import BooksPage from '@/features/books/BooksPage';

export const metadata: Metadata = { title: 'Books', robots: { index: false } };

export default function Page() {
  return <BooksPage />;
}
