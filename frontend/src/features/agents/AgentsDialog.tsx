'use client';

import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { useRequest } from '@/shared/hooks/useRequest';
import ConfirmButton from '@/shared/ui/ConfirmButton';
import Dialog from '@/shared/ui/Dialog';
import Dropdown from '@/shared/ui/Dropdown';
import FormError from '@/shared/ui/FormError';
import { useNotices } from '@/shared/ui/Notices';
import { createToken, disconnectAgent, fetchAgents, type Agent, type Overview, type Permissions } from './api';
import PermissionSwitches from './PermissionSwitches';

const GUIDE_URL = 'https://github.com/Kiarash-Sanei/pixel-planner/blob/main/docs/mcp.md';
const LIFETIMES = { '7': '1 week', '30': '1 month', '90': '3 months', '365': '1 year' };
const SHOWN_CHANGES = 10;

const formatTime = (time: string) => new Date(time).toLocaleString('en', { dateStyle: 'medium', timeStyle: 'short' });
const words = (name: string) => name.replaceAll('_', ' ');

/** AI agents that may use this account: how to add one, what each may do, and what they changed. */
export default function AgentsDialog({ onClose }: { onClose: () => void }) {
  const { notify } = useNotices();
  const { busy, error, run } = useRequest(true);
  const [overview, setOverview] = useState<Overview | null>(null);
  const [adding, setAdding] = useState(false);
  const load = useCallback(async () => setOverview(await fetchAgents()), []);
  useEffect(() => { run(load); }, [run, load]);

  const address = typeof location === 'undefined' ? '' : `${location.origin}/api/mcp/`;
  const copy = (text: string, done: string) => run(async () => {
    await navigator.clipboard.writeText(text);
    notify(done);
  });
  const disconnect = (agent: Agent) => run(async () => {
    await disconnectAgent(agent.id);
    await load();
    notify(`${agent.name} disconnected`);
  });

  return (
    <Dialog title="Connected agents" onClose={onClose}>
      <section className="dialog-section">
        <p>Let Claude, ChatGPT or another AI agent use your planner. Add this address there as a custom connector, then log in and choose what it may do.</p>
        <div className="copy-row">
          <code>{address}</code>
          <button type="button" className="btn-soft-sm" onClick={() => copy(address, 'Address copied')}>Copy address</button>
        </div>
        <p className="dialog-hint"><a href={GUIDE_URL} target="_blank" rel="noopener noreferrer">Step-by-step guide</a></p>
      </section>

      <FormError>{error}</FormError>
      {!overview && busy && <p role="status">Loading…</p>}
      {overview && (
        <>
          <section className="dialog-section" aria-labelledby="agents-heading">
            <h3 id="agents-heading">Connected</h3>
            {!overview.agents.length && <p className="dialog-hint">No agents yet.</p>}
            <ul className="agents">
              {overview.agents.map(agent => (
                <li key={agent.id}>
                  <div>
                    <strong><bdi>{agent.name}</bdi></strong>
                    <span>May use: {agent.permissions.join(', ')}</span>
                    <span>{agent.last_used_at ? `Last used ${formatTime(agent.last_used_at)}` : 'Not used yet'}{agent.expires_at && ` · Token ends ${agent.expires_at}`}</span>
                  </div>
                  <ConfirmButton label="Disconnect" confirmLabel="Tap again" disabled={busy} onConfirm={() => disconnect(agent)} />
                </li>
              ))}
            </ul>
            {adding
              ? <TokenForm permissions={overview.permissions} onCreated={load} onCopy={copy} onDone={() => setAdding(false)} />
              : <button type="button" className="btn-soft" onClick={() => setAdding(true)}>Create a token</button>}
            {!adding && <p className="dialog-hint">Only for agents that can&apos;t log in through the browser.</p>}
          </section>

          {overview.actions.length > 0 && (
            <section className="dialog-section" aria-labelledby="changes-heading">
              <h3 id="changes-heading">Latest changes by agents</h3>
              <ul className="agent-changes">
                {overview.actions.slice(0, SHOWN_CHANGES).map((action, index) => (
                  <li key={index}>
                    <span><bdi>{action.agent}</bdi>: {words(action.tool)}{action.target && ` (${action.target.replace('T', ' ')})`}</span>
                    <time dateTime={action.at}>{formatTime(action.at)}</time>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </>
      )}
    </Dialog>
  );
}

type TokenFormProps = {
  permissions: Permissions;
  onCreated: () => Promise<void>;
  onCopy: (text: string, done: string) => void;
  onDone: () => void;
};

function TokenForm({ permissions, onCreated, onCopy, onDone }: TokenFormProps) {
  const { busy, error, run } = useRequest();
  const [name, setName] = useState('');
  const [chosen, setChosen] = useState(['read']);
  const [days, setDays] = useState<keyof typeof LIFETIMES>('30');
  const [token, setToken] = useState('');

  if (token) return (
    <div className="form">
      <p>Copy the token now. It won&apos;t be shown again, and anyone who has it can use your planner.</p>
      <div className="copy-row">
        <code>{token}</code>
        <button type="button" className="btn-soft-sm" onClick={() => onCopy(token, 'Token copied')}>Copy token</button>
      </div>
      <button type="button" className="btn-soft" onClick={onDone}>Done</button>
    </div>
  );

  const submit = (event: FormEvent) => {
    event.preventDefault();
    run(async () => {
      setToken((await createToken({ name, permissions: chosen, days: Number(days) })).token);
      await onCreated();
    });
  };

  return (
    <form className="form" onSubmit={submit}>
      <label>Agent name
        <input type="text" required maxLength={100} autoComplete="off" value={name} onChange={event => setName(event.target.value)} />
      </label>
      <PermissionSwitches permissions={permissions} chosen={chosen} onChange={setChosen} />
      <Dropdown label="Works for" value={days} options={LIFETIMES} onChange={setDays} />
      <FormError>{error}</FormError>
      <div className="dialog-btn-row">
        <button type="submit" className="btn-primary" disabled={busy || !chosen.length}>Create token</button>
        <button type="button" className="btn-soft" onClick={onDone}>Cancel</button>
      </div>
    </form>
  );
}
