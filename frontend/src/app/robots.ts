import type { MetadataRoute } from 'next';
import { SITE } from '@/shared/lib/site';

export default function robots(): MetadataRoute.Robots {
  // Other pages say `noindex` themselves, which search engines can only see if they may open them.
  return { rules: { userAgent: '*', allow: '/', disallow: '/api/' }, sitemap: `${SITE.url}/sitemap.xml` };
}
