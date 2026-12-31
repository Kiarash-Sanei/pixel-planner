export const REPO_URL = 'https://github.com/Kiarash-Sanei/mood-pixels';

/** URL of a file in public/, including the GitHub Pages path prefix. */
export const asset = (path: string) => (process.env.NEXT_PUBLIC_BASE_PATH ?? '') + path;
