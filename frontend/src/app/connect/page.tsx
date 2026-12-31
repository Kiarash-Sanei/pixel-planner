import type { Metadata } from 'next';
import ConnectPage from '@/features/agents/ConnectPage';

export const metadata: Metadata = { title: 'Connect an agent', robots: { index: false } };

export default function Page() {
  return <ConnectPage />;
}
