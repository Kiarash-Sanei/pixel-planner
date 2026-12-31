import type { ReactNode } from 'react';
import Shell from '@/features/shell/Shell';

export default function SiteLayout({ children }: { children: ReactNode }) {
  return <Shell>{children}</Shell>;
}
