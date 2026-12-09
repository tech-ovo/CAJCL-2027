import React from 'react';
import { useCertamen } from '../context/CertamenContext';

/* What a visitor sees when they cannot play yet: still loading, not signed
 * in, not approved, sheet not submitted, or the server is out of reach. */
export const Gate: React.FC = () => {
  const { access, refreshHome } = useCertamen();

  if (access.state === 'loading') {
    return (
      <div className="waking" role="status">
        <span className="waking__dot" aria-hidden="true" />
        <span>Loading the arena…</span>
      </div>
    );
  }

  if (access.state === 'signed_out') {
    return (
      <div className="empty">
        <h3>Sign in first</h3>
        <p>The arena uses your convention sign-in, so your points count for your chapter.</p>
        <p><a className="btn btn--primary" href="../#/sign-in">Sign in</a></p>
      </div>
    );
  }

  if (access.state === 'error') {
    return (
      <div className="empty">
        <h3>The arena did not load</h3>
        <p>{access.message}</p>
        <p><button type="button" className="btn" onClick={() => refreshHome()}>Try again</button></p>
      </div>
    );
  }

  if (access.state === 'closed') {
    const needsSheet = /activity sheet/i.test(access.message);
    return (
      <div className="empty">
        <h3>Not open for you yet</h3>
        <p>{access.message}</p>
        <p>
          {needsSheet
            ? <a className="btn btn--primary" href="../#/activity-sheet">Open your activity sheet</a>
            : <a className="btn" href="../">Back to the convention site</a>}
        </p>
      </div>
    );
  }

  return null;
};
