import type { Metadata } from 'next';
import Link from 'next/link';
import Shell from '@/features/shell/Shell';

export const metadata: Metadata = { title: 'Page not found · Mood Pixels' };

export default function NotFound() {
  return (
    <Shell>
      <section className="panel not-found">
        <h1 className="plan-title">Page not found</h1>
        <p>There is nothing at this address. Days look like <code>/2026-12-31/</code>.</p>
        <Link href="/">Go to the calendar</Link>
      </section>
    </Shell>
  );
}
