import type { MetadataRoute } from 'next';
import { SITE } from '@/shared/lib/site';

/** Only the front page. Everything else is private. */
export default function sitemap(): MetadataRoute.Sitemap {
  return [{ url: `${SITE.url}/` }];
}
