import React, { useRef, useEffect } from 'react';
import { useCertamen, BUZZ_SECONDS } from '../context/CertamenContext';
import { FormattedText } from './FormattedText';
import { Category } from '../types/certamen';
import { Gate } from './Gate';

export const CATEGORY_NAMES: Record<Category, string> = {
  grammar: 'Grammar',
  mythology: 'Mythology',
  history: 'History',
  culture: 'Culture',
  literature: 'Literature',
};

const capitalise = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

/* Text with every email address made a mailto link. */
export const LinkedText: React.FC<{ text: string }> = ({ text }) => {
  const parts = text.split(/([^\s@]+@[^\s@]+\.[a-z]{2,})/i);
  return (
    <>
      {parts.map((part, i) =>
        i % 2 === 1 ? <a key={i} href={`mailto:${part.replace(/[.,;:]+$/, '')}`}>{part}</a> : part
      )}
    </>
  );
};

export const BuzzerArena: React.FC = () => {
  const {
    access,
    home,
    record,
    currentQuestion,
    gameStage,
    revealedText,
    fullQuestionText,
    timeLeft,
    buzzLeft,
    userAnswerInput,
    setUserAnswerInput,
    lastEvaluation,
    problem,
    startQuestion,
    buzz,
    submitAnswer,
    skipQuestion,
    nextStep,
    settings,
    updateSettings,
    pointsThisSitting,
  } = useCertamen();

  const isLoading = gameStage === 'loading';
  const isReading = gameStage === 'reading_tossup';
  const isBuzzed = gameStage === 'buzzed_tossup' || gameStage === 'checking';
  const isChecking = gameStage === 'checking';
  const isResult = gameStage === 'result_tossup';

  const progressPercent =
    fullQuestionText.length > 0
      ? Math.min(100, Math.round((revealedText.length / fullQuestionText.length) * 100))
      : 0;

  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (gameStage === 'buzzed_tossup') {
      setTimeout(() => inputRef.current?.focus(), 50);
    }
  }, [gameStage]);

  if (access.state !== 'open') return <Gate />;

  const handleKeyDownInput = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      submitAnswer();
    }
  };

  const accepted = currentQuestion?.answers || [];
  const explanation = currentQuestion?.explanation;
  const chapterPoints = home ? home.me.correct : 0;

  return (
    <section>
      <div className="page-head">
        <div>
          <h1>Certamen Arena</h1>
          <p className="small muted">
            Press <span className="key">Space</span> to start and to buzz,{' '}
            <span className="key">N</span> for the next question.
          </p>
        </div>
        <p className="label">
          {record.stats.currentStreak > 1 && <>Streak <span className="mono">{record.stats.currentStreak}</span> &middot; </>}
          Your points <span className="mono">{chapterPoints}</span>
          {pointsThisSitting > 0 && <> &middot; today <span className="mono">+{pointsThisSitting}</span></>}
        </p>
      </div>

      <div className="tabula stage" aria-live="polite">
        <div className="tabula__row stage__meta">
          {currentQuestion && !isLoading ? (
            <p className="label label--ink">
              {CATEGORY_NAMES[currentQuestion.category] ?? currentQuestion.category} &middot;{' '}
              {capitalise(currentQuestion.difficulty)}
            </p>
          ) : (
            <p className="label">Ready</p>
          )}
        </div>

        {gameStage === 'idle' || isLoading ? (
          <div className="stage__idle">
            <button type="button" className="btn btn--primary buzz" onClick={() => startQuestion()} disabled={isLoading}>
              {isLoading ? (
                <><span className="btn__spinner" aria-hidden="true" />Finding a question</>
              ) : (
                <>Start <span className="key">Space</span></>
              )}
            </button>
            {problem && <p className="small danger" role="alert"><LinkedText text={problem} /></p>}
            {!problem && (
              <p className="small muted">
                Every question you get right is a point for {home?.chapter || 'your chapter'}, once per question.
              </p>
            )}
          </div>
        ) : (
          <>
            {settings.readerMode === 'audio' && isReading ? (
              <p className="pulse-line">
                <span className="waking__dot" aria-hidden="true" />
                The moderator is reading aloud. Press Space to buzz.
              </p>
            ) : (
              <p className="stage__text">
                <FormattedText text={isResult ? fullQuestionText : revealedText} />
                {isReading && <span className="caret" aria-hidden="true" />}
              </p>
            )}

            <div className="progress" aria-hidden="true">
              <div className="progress__fill" style={{ width: `${progressPercent}%` }} />
            </div>
          </>
        )}

        {isReading && buzzLeft !== null && (
          <div className="buzz-window" role="timer" aria-live="off">
            <span className="small">{buzzLeft} s to buzz</span>
            <div className="progress progress--time" aria-hidden="true">
              <div className="progress__fill" style={{ width: `${(buzzLeft / BUZZ_SECONDS) * 100}%` }} />
            </div>
          </div>
        )}

        {isReading && (
          <div className="btn-row">
            <button type="button" className="btn btn--primary buzz" onClick={buzz}>
              Buzz <span className="key">Space</span>
            </button>
            <button type="button" className="btn btn--quiet" onClick={skipQuestion}>
              Skip
            </button>
          </div>
        )}

        {isBuzzed && (
          <div className="field field--wide">
            <label htmlFor="answer">
              Your answer{' '}
              {!isChecking && (
                <span className={`timer${timeLeft <= 2 ? ' timer--low' : ''}`}>{timeLeft} s left</span>
              )}
            </label>
            <div className="answer-row">
              <input
                id="answer"
                ref={inputRef}
                type="text"
                autoComplete="off"
                autoCorrect="off"
                autoCapitalize="off"
                spellCheck={false}
                value={userAnswerInput}
                onChange={(e) => setUserAnswerInput(e.target.value)}
                onKeyDown={handleKeyDownInput}
                placeholder="In Latin or English"
                disabled={isChecking}
              />
              <button type="button" className="btn btn--primary" onClick={submitAnswer} disabled={isChecking}>
                {isChecking ? <><span className="btn__spinner" aria-hidden="true" />Checking</> : 'Submit'}
              </button>
            </div>
            {problem && <p className="small danger" role="alert"><LinkedText text={problem} /></p>}
            {!isChecking && (
              <div className="btn-row" style={{ marginTop: 'var(--space-3)' }}>
                <button type="button" className="btn btn--quiet btn--small" onClick={skipQuestion}>
                  Pass
                </button>
              </div>
            )}
          </div>
        )}

        {isResult && lastEvaluation && currentQuestion && (
          <div>
            {lastEvaluation.wasSkipped ? (
              <p className="verdict verdict--wrong">
                <span aria-hidden="true">—</span>
                <span>{lastEvaluation.timedOut ? 'Time — nobody buzzed' : 'Skipped'}</span>
                <span className="verdict__latin">Praetermissum</span>
              </p>
            ) : (
              <p className={`verdict ${lastEvaluation.isCorrect ? 'verdict--right' : 'verdict--wrong'}`}>
                <span aria-hidden="true">{lastEvaluation.isCorrect ? '✓' : '✗'}</span>
                <span>
                  {lastEvaluation.isCorrect ? 'Correct' : lastEvaluation.timedOut ? 'Time is up' : 'Incorrect'}
                </span>
                <span className="verdict__latin">{lastEvaluation.isCorrect ? 'Optimē!' : 'Ēheu!'}</span>
              </p>
            )}
            {lastEvaluation.isCorrect && (
              <p className="small muted">
                {lastEvaluation.earned
                  ? `+1 for ${home?.chapter || 'your chapter'}.`
                  : 'You already scored this one, so no new point.'}
              </p>
            )}

            <dl className="detail answers">
              <dt>Accepted</dt>
              <dd>
                {accepted.map((ans, i) => (
                  <React.Fragment key={i}>
                    {i > 0 && ' · '}
                    <span>{ans}</span>
                  </React.Fragment>
                ))}
              </dd>
            </dl>

            {explanation && (
              <p className="note"><FormattedText text={explanation} /></p>
            )}

            <div className="btn-row" style={{ marginTop: 'var(--space-5)' }}>
              <button type="button" className="btn btn--primary" onClick={nextStep}>
                Next question <span className="key">N</span>
              </button>
            </div>
          </div>
        )}
      </div>

      <div className="dials">
        <div className="dial">
          <span className="label">Reader</span>
          <span className="seg">
            <button
              type="button"
              className="btn btn--small"
              aria-pressed={settings.readerMode === 'visual'}
              onClick={() => updateSettings({ readerMode: 'visual' })}
            >
              Text
            </button>
            <button
              type="button"
              className="btn btn--small"
              aria-pressed={settings.readerMode === 'audio'}
              onClick={() => updateSettings({ readerMode: 'audio' })}
            >
              Voice
            </button>
          </span>
        </div>

        <label className="dial">
          <span className="label">Pace</span>
          {settings.readerMode === 'visual' ? (
            <input
              type="range"
              min="20"
              max="90"
              step="5"
              value={110 - settings.readingSpeed}
              onChange={(e) => updateSettings({ readingSpeed: 110 - Number(e.target.value) })}
            />
          ) : (
            <input
              type="range"
              min="0.75"
              max="1.5"
              step="0.05"
              value={settings.speechRate || 1.0}
              onChange={(e) => updateSettings({ speechRate: Number(e.target.value) })}
            />
          )}
        </label>

        <label className="check">
          <input
            type="checkbox"
            checked={settings.soundEnabled}
            onChange={(e) => updateSettings({ soundEnabled: e.target.checked })}
          />
          Sounds
        </label>
      </div>
    </section>
  );
};
