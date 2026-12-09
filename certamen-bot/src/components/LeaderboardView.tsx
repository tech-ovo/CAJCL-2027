import React, { useEffect, useState } from 'react';
import { useCertamen } from '../context/CertamenContext';
import { Gate } from './Gate';

/* Chapters ranked by points: every question one of their delegates has got
 * right counts once for that delegate. There is deliberately no individual
 * scoreboard, so no player is named. */
export const LeaderboardView: React.FC = () => {
  const { access, home, refreshHome } = useCertamen();
  const [isLoading, setIsLoading] = useState<boolean>(false);

  const reload = async () => {
    setIsLoading(true);
    try {
      await refreshHome();
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    reload();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  if (access.state !== 'open' && access.state !== 'closed') return <Gate />;
  const entries = home ? home.leaderboard : [];

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Chapters</h1>
          <p className="small muted">One point for each question a delegate gets right, once per question.</p>
        </div>
        <button type="button" className="btn btn--small" onClick={reload} disabled={isLoading}>
          {isLoading && <span className="btn__spinner" aria-hidden="true" />}
          {isLoading ? 'Refreshing' : 'Refresh'}
        </button>
      </div>

      {entries.length === 0 ? (
        <div className="empty">
          <h3>No points yet</h3>
          <p>Answer a question in the arena to put your chapter on the board.</p>
        </div>
      ) : (
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>Rank</th>
                <th>Chapter</th>
                <th className="num">Players</th>
                <th className="num">Points per player</th>
                <th className="num">Points</th>
              </tr>
            </thead>
            <tbody>
              {entries.map((entry) => {
                const isYours = !!home && entry.school_id === home.my_school_id;
                return (
                  <tr key={entry.school_id} className={isYours ? 'is-you' : undefined}>
                    <td className="rank">{entry.rank}</td>
                    <td>
                      {entry.chapter}
                      {isYours && <span className="label" style={{ marginLeft: 'var(--space-2)' }}>Yours</span>}
                    </td>
                    <td className="num">{entry.players}</td>
                    <td className="num">{entry.per_player}</td>
                    <td className="num">{entry.correct}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
};
