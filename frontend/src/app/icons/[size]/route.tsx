import { ImageResponse } from 'next/og';
import { AppIcon } from '@/shared/ui/pixels';

export const dynamicParams = false;
export const generateStaticParams = () => [{ size: '192' }, { size: '512' }];

/** The PNG icons in the manifest, which Android needs for the installed app. */
export async function GET(_: Request, { params }: { params: Promise<{ size: string }> }) {
  const side = Number((await params).size);
  return new ImageResponse(<AppIcon size={side} />, { width: side, height: side });
}
