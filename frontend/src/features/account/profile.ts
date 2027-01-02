import { api } from '@/shared/lib/api';
import type { CalendarName } from '@/shared/lib/calendars';
import { THEME } from '@/shared/lib/theme';

export type Profile = { username: string; name: string; nickname: string; avatar: string | null; time_zone: string; main_calendar: CalendarName };

export const shownName = ({ nickname, name, username }: Profile) => nickname || name || username;

export const saveNames = (names: { name: string; nickname: string }) => api<Profile>('PUT', 'profile/', names);
export const saveCalendar = (main_calendar: CalendarName) => api<Profile>('PUT', 'profile/calendar/', { main_calendar });
/** The server needs this to know what today is. */
export async function reportZone(profile: Profile): Promise<Profile> {
  const time_zone = Intl.DateTimeFormat().resolvedOptions().timeZone;
  if (!time_zone || time_zone === profile.time_zone) return profile;
  return api<Profile>('PUT', 'profile/zone/', { time_zone }).catch(() => profile); // Not worth stopping for.
}
export const deleteAvatar = () => api<Profile>('DELETE', 'profile/avatar/');
export const changePassword = (current: string, next: string) => api('PUT', 'profile/password/', { current, new: next });

const SIZE = 256;

/** Crops the picture to a small square here, so the original never leaves the device. */
export async function uploadAvatar(file: File): Promise<Profile> {
  const picture = await createImageBitmap(file).catch(() => {
    throw Error('That file is not a picture this browser can open.');
  });
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = SIZE;
  const ctx = canvas.getContext('2d')!;
  ctx.fillStyle = THEME.surface; // Behind transparent pictures; JPEG has no transparency.
  ctx.fillRect(0, 0, SIZE, SIZE);
  const side = Math.min(picture.width, picture.height);
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(picture, (picture.width - side) / 2, (picture.height - side) / 2, side, side, 0, 0, SIZE, SIZE);
  picture.close();
  return api<Profile>('PUT', 'profile/avatar/', { image: canvas.toDataURL('image/jpeg', 0.88).split(',')[1] });
}
