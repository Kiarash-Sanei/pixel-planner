'use client';

import { useEffect, useState } from 'react';
import { useRequest } from '@/shared/hooks/useRequest';
import FormError from '@/shared/ui/FormError';
import { answerRequest, fetchRequest, type Request } from './api';
import PermissionSwitches from './PermissionSwitches';

/** Where an AI agent sends the user to be approved. The query says which agent, and where to go back to. */
export default function ConnectPage() {
  const { busy, error, run } = useRequest(true);
  const [request, setRequest] = useState<Request | null>(null);
  const [chosen, setChosen] = useState<string[]>([]);

  useEffect(() => {
    run(async () => {
      if (!location.search) throw Error('Open this page from the agent you want to connect.');
      const found = await fetchRequest(location.search);
      setRequest(found);
      // Changing the account is rarely needed, so it has to be switched on.
      setChosen(Object.keys(found.permissions).filter(name => name !== 'account'));
    });
  }, [run]);

  const answer = (allow: boolean) => run(async () => {
    location.assign(await answerRequest(location.search, { allow, permissions: chosen }));
  });

  return (
    <main className="connect-page">
      <section className="panel connect" aria-labelledby="connect-heading">
        <h1 id="connect-heading" className="plan-title">Connect an agent</h1>
        {!request && busy && <p role="status">Loading…</p>}
        {request && (
          <>
            <p><strong><bdi>{request.name}</bdi></strong> wants to use your Pixel Planner.</p>
            <p className="dialog-hint">
              {request.verified_site
                ? <>It belongs to <strong>{request.verified_site}</strong>.</>
                : 'It chose this name itself, so continue only if you just started connecting it.'}
              {' '}Afterwards you go back to <strong>{request.returns_to}</strong>.
            </p>
            <PermissionSwitches permissions={request.permissions} chosen={chosen} onChange={setChosen} />
            <p className="dialog-hint">Whatever it reads is sent to the company that runs it. You can disconnect it at any time.</p>
          </>
        )}
        <FormError>{error}</FormError>
        {request && (
          <div className="dialog-btn-row">
            <button type="button" className="btn-primary" disabled={busy || !chosen.length} onClick={() => answer(true)}>Allow</button>
            <button type="button" className="btn-soft" disabled={busy} onClick={() => answer(false)}>Cancel</button>
          </div>
        )}
      </section>
    </main>
  );
}
