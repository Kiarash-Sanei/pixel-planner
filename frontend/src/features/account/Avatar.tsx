import { shownName, type Profile } from './profile';

export default function Avatar({ profile, large }: { profile: Profile; large?: boolean }) {
  const className = large ? 'avatar avatar-large' : 'avatar';
  // eslint-disable-next-line @next/next/no-img-element -- private and already tiny, so there is nothing to optimize
  if (profile.avatar) return <img className={className} src={profile.avatar} alt="" />;
  return <span className={className} aria-hidden="true">{[...shownName(profile)][0].toUpperCase()}</span>;
}
