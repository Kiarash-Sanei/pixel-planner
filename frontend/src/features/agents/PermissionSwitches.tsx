import type { Permissions } from './api';

type Props = { permissions: Permissions; chosen: string[]; onChange: (chosen: string[]) => void };

/** What an agent may do, each with its own checkbox. */
export default function PermissionSwitches({ permissions, chosen, onChange }: Props) {
  return (
    <fieldset className="permissions">
      <legend>What it may do</legend>
      {Object.entries(permissions).map(([name, help]) => (
        <label key={name} className="permission">
          <input type="checkbox" checked={chosen.includes(name)}
            onChange={event => onChange(event.target.checked ? [...chosen, name] : chosen.filter(other => other !== name))} />
          <span><strong>{name[0].toUpperCase() + name.slice(1)}</strong>{help}</span>
        </label>
      ))}
    </fieldset>
  );
}
