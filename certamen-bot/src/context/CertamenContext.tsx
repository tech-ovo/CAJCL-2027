import React, { createContext, useContext, useState, useEffect, useCallback, useRef } from 'react';
import {
  Category,
  Question,
  UserStats,
  QuestionAttemptLog,
  AppSettings,
} from '../types/certamen';
import { soundService } from '../services/audioService';
import { arena, ArenaError, ArenaHome, ServerQuestion, isSignedIn } from '../services/arenaService';
import confetti from 'canvas-confetti';

/* Questions come one at a time from the server, a mix of every subject and
 * level, and the answer is checked there. Each question a player gets right
 * is one point for their chapter, once per question. What stays on this device
 * is the player's own record: streaks, accuracy by subject, history. */

const STORAGE_KEY_SETTINGS = 'certamen.settings.v2';
const statsKey = (personId: number) => `certamen.stats.v2.${personId}`;

const blankStats = (): UserStats => ({
  totalAnswered: 0,
  totalCorrect: 0,
  currentStreak: 0,
  bestStreak: 0,
  averageBuzzPercentage: 0,
  totalBuzzes: 0,
  byCategory: {
    grammar: { answered: 0, correct: 0 },
    mythology: { answered: 0, correct: 0 },
    history: { answered: 0, correct: 0 },
    culture: { answered: 0, correct: 0 },
    literature: { answered: 0, correct: 0 },
  },
});

export interface LocalRecord {
  stats: UserStats;
  history: QuestionAttemptLog[];
}

// Confetti draws on a canvas, so it cannot take var(). Read the palette from
// the site's tokens.css at the moment of firing, so a re-skin reaches it too.
function brandColours(): string[] | undefined {
  const css = getComputedStyle(document.documentElement);
  const colours = ['--purple', '--gold', '--lavender', '--blue']
    .map((name) => css.getPropertyValue(name).trim())
    .filter(Boolean);
  return colours.length ? colours : undefined;
}

/* How long, after the whole question has been read, a player has to buzz
 * before the question is dead (a moderator calls time after a few seconds). */
export const BUZZ_SECONDS = 5;

const DEFAULT_SETTINGS: AppSettings = {
  readerMode: 'visual',
  readingSpeed: 45,
  timerDuration: 6,
  soundEnabled: true,
  confettiEnabled: true,
  speechRate: 1.0,
};

export type GameStage = 'idle' | 'loading' | 'reading_tossup' | 'buzzed_tossup' | 'checking' | 'result_tossup';

export interface Verdict {
  isCorrect: boolean;
  earned: boolean;
  wasSkipped: boolean;
  timedOut: boolean;
}

/* 'loading' until /me/certamen answers; then who may play. */
export type Access =
  | { state: 'loading' }
  | { state: 'signed_out' }
  | { state: 'error'; message: string }
  | { state: 'closed'; message: string }
  | { state: 'open' };

interface CertamenContextType {
  access: Access;
  home: ArenaHome | null;
  record: LocalRecord;
  settings: AppSettings;
  currentQuestion: Question | null;
  gameStage: GameStage;
  revealedText: string;
  fullQuestionText: string;
  timeLeft: number;
  /* Seconds left to buzz once the question is fully read; null while reading. */
  buzzLeft: number | null;
  userAnswerInput: string;
  lastEvaluation: Verdict | null;
  problem: string;
  pointsThisSitting: number;

  startQuestion: () => void;
  buzz: () => void;
  setUserAnswerInput: (val: string) => void;
  submitAnswer: () => void;
  skipQuestion: () => void;
  nextStep: () => void;
  updateSettings: (newSettings: Partial<AppSettings>) => void;
  resetUserStats: () => void;
  refreshHome: () => Promise<void>;
}

const CertamenContext = createContext<CertamenContextType | undefined>(undefined);

function loadRecord(personId: number | null): LocalRecord {
  if (personId == null) return { stats: blankStats(), history: [] };
  try {
    const saved = localStorage.getItem(statsKey(personId));
    if (saved) {
      const parsed = JSON.parse(saved);
      return {
        stats: { ...blankStats(), ...(parsed.stats || {}) },
        history: Array.isArray(parsed.history) ? parsed.history : [],
      };
    }
  } catch {
    // ignore
  }
  return { stats: blankStats(), history: [] };
}

export const CertamenProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [settings, setSettings] = useState<AppSettings>(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEY_SETTINGS);
      return saved ? { ...DEFAULT_SETTINGS, ...JSON.parse(saved) } : DEFAULT_SETTINGS;
    } catch {
      return DEFAULT_SETTINGS;
    }
  });

  const [access, setAccess] = useState<Access>(() =>
    isSignedIn() ? { state: 'loading' } : { state: 'signed_out' }
  );
  const [home, setHome] = useState<ArenaHome | null>(null);
  const [record, setRecord] = useState<LocalRecord>(() => loadRecord(null));

  const [currentQuestion, setCurrentQuestion] = useState<Question | null>(null);
  const [gameStage, setGameStage] = useState<GameStage>('idle');
  const [revealedText, setRevealedText] = useState<string>('');
  const [userAnswerInput, setUserAnswerInput] = useState<string>('');
  const [timeLeft, setTimeLeft] = useState<number>(0);
  const [buzzLeft, setBuzzLeft] = useState<number | null>(null);
  const [lastEvaluation, setLastEvaluation] = useState<Verdict | null>(null);
  const [problem, setProblem] = useState<string>('');
  const [pointsThisSitting, setPointsThisSitting] = useState<number>(0);

  const typewriterTimerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const countdownTimerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const deadTimerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  // Set once `finish` exists, so the buzz window can call it.
  const finishRef = useRef<(answer: string, how: { skipped?: boolean; timedOut?: boolean }) => void>(() => undefined);
  const nextQuestionRef = useRef<Promise<ServerQuestion> | null>(null);
  // The handlers below read these, so a stale closure never sees old state.
  const stateRef = useRef({ gameStage, currentQuestion, revealedText, userAnswerInput });
  stateRef.current = { gameStage, currentQuestion, revealedText, userAnswerInput };

  const personId = home ? home.person_id : null;

  useEffect(() => {
    soundService.setMuted(!settings.soundEnabled);
  }, [settings.soundEnabled]);

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY_SETTINGS, JSON.stringify(settings));
    } catch {
      // ignore
    }
  }, [settings]);

  useEffect(() => {
    if (personId == null) return;
    try {
      localStorage.setItem(statsKey(personId), JSON.stringify(record));
    } catch {
      // ignore
    }
  }, [record, personId]);

  const refreshHome = useCallback(async () => {
    if (!isSignedIn()) {
      setAccess({ state: 'signed_out' });
      return;
    }
    try {
      const fresh = await arena.home();
      setHome((prev) => {
        if (!prev || prev.person_id !== fresh.person_id) setRecord(loadRecord(fresh.person_id));
        return fresh;
      });
      setAccess(fresh.can_play ? { state: 'open' } : { state: 'closed', message: fresh.reason || '' });
    } catch (error) {
      if (error instanceof ArenaError && error.status === 401) {
        setAccess({ state: 'signed_out' });
      } else if (error instanceof ArenaError && error.status === 403) {
        setAccess({ state: 'closed', message: error.message });
      } else {
        setAccess({ state: 'error', message: (error as Error).message });
      }
    }
  }, []);

  useEffect(() => {
    refreshHome();
  }, [refreshHome]);

  const fullQuestionText = currentQuestion?.tossup || '';

  const stopTypewriter = useCallback(() => {
    if (typewriterTimerRef.current) {
      clearInterval(typewriterTimerRef.current);
      typewriterTimerRef.current = null;
    }
  }, []);

  const stopCountdown = useCallback(() => {
    if (countdownTimerRef.current) {
      clearInterval(countdownTimerRef.current);
      countdownTimerRef.current = null;
    }
    if (deadTimerRef.current) {
      clearInterval(deadTimerRef.current);
      deadTimerRef.current = null;
    }
    setBuzzLeft(null);
  }, []);

  /* The question has been read to the end: a few seconds to buzz, then dead. */
  const startBuzzWindow = useCallback(() => {
    if (deadTimerRef.current) clearInterval(deadTimerRef.current);
    let left = BUZZ_SECONDS;
    setBuzzLeft(left);
    deadTimerRef.current = setInterval(() => {
      left -= 1;
      setBuzzLeft(Math.max(0, left));
      if (left <= 0) {
        if (deadTimerRef.current) clearInterval(deadTimerRef.current);
        deadTimerRef.current = null;
        if (stateRef.current.gameStage === 'reading_tossup') {
          finishRef.current('', { skipped: true, timedOut: true });
        }
      }
    }, 1000);
  }, []);

  useEffect(() => {
    return () => {
      stopTypewriter();
      stopCountdown();
    };
  }, [stopTypewriter, stopCountdown]);

  /* Ask for the next question while this one is being played, so "Next"
   * is instant. A failed prefetch is simply asked for again. */
  const prefetch = useCallback(() => {
    const pending = arena.question();
    pending.catch(() => undefined);
    nextQuestionRef.current = pending;
  }, []);

  const startQuestion = useCallback(async () => {
    stopTypewriter();
    stopCountdown();
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
    if (stateRef.current.gameStage === 'loading') return;

    setProblem('');
    setGameStage('loading');
    let served: ServerQuestion;
    try {
      const pending = nextQuestionRef.current || arena.question();
      nextQuestionRef.current = null;
      try {
        served = await pending;
      } catch {
        served = await arena.question();
      }
    } catch (error) {
      setProblem((error as Error).message);
      setGameStage('idle');
      if (error instanceof ArenaError && (error.status === 401 || error.status === 403 || error.status === 422)) {
        refreshHome();
      }
      return;
    }
    prefetch();

    const selected: Question = { ...served, answers: [] };
    setCurrentQuestion(selected);
    setRevealedText('');
    setUserAnswerInput('');
    setLastEvaluation(null);
    setGameStage('reading_tossup');

    const targetText = selected.tossup;
    let charIdx = 0;

    if (settings.readerMode === 'audio' && 'speechSynthesis' in window) {
      const utterance = new SpeechSynthesisUtterance(targetText);
      utterance.rate = settings.speechRate || 1.0;
      utterance.lang = 'en-US';
      if (settings.selectedVoiceURI) {
        const matched = window.speechSynthesis.getVoices().find((v) => v.voiceURI === settings.selectedVoiceURI);
        if (matched) utterance.voice = matched;
      }
      utterance.onboundary = (e) => {
        if (e.charIndex !== undefined) {
          setRevealedText(targetText.substring(0, Math.min(targetText.length, e.charIndex + (e.charLength || 6))));
        }
      };
      utterance.onend = () => {
        setRevealedText(targetText);
        if (stateRef.current.gameStage === 'reading_tossup') startBuzzWindow();
      };
      window.speechSynthesis.speak(utterance);
    } else {
      typewriterTimerRef.current = setInterval(() => {
        charIdx += 2;
        if (charIdx >= targetText.length) {
          setRevealedText(targetText);
          stopTypewriter();
          startBuzzWindow();
        } else {
          setRevealedText(targetText.substring(0, charIdx));
        }
      }, settings.readingSpeed);
    }
  }, [
    prefetch,
    refreshHome,
    settings.readerMode,
    settings.readingSpeed,
    settings.selectedVoiceURI,
    settings.speechRate,
    startBuzzWindow,
    stopCountdown,
    stopTypewriter,
  ]);

  /* Send the answer (blank = a pass) and show the verdict. */
  const finish = useCallback(
    async (answer: string, how: { skipped?: boolean; timedOut?: boolean }) => {
      stopTypewriter();
      stopCountdown();
      if ('speechSynthesis' in window) window.speechSynthesis.cancel();
      const { currentQuestion: question, revealedText: shown } = stateRef.current;
      if (!question) return;

      const buzzPercent = Math.min(
        100,
        Math.round((shown.length / (question.tossup.length || 1)) * 100)
      );
      setGameStage('checking');
      setProblem('');
      let result;
      try {
        result = await arena.answer(question.id, how.skipped ? '' : answer);
      } catch (error) {
        // Back to the start, with the message: N or Space goes on to the next
        // question. (Staying on the answer box left nothing that worked.)
        setProblem((error as Error).message);
        setCurrentQuestion(null);
        setGameStage('idle');
        return;
      }

      const verdict: Verdict = {
        isCorrect: result.correct,
        earned: result.earned,
        wasSkipped: !!how.skipped,
        timedOut: !!how.timedOut,
      };
      const answered: Question = {
        ...question,
        answers: result.answers || [],
        explanation: result.explanation || undefined,
      };
      setCurrentQuestion(answered);
      setRevealedText(answered.tossup);
      setLastEvaluation(verdict);
      setHome((prev) => (prev ? { ...prev, me: result.me } : prev));

      if (result.correct) {
        soundService.playCorrect();
        if (settings.confettiEnabled !== false) {
          confetti({ particleCount: result.earned ? 60 : 30, spread: 60, origin: { y: 0.7 }, colors: brandColours() });
        }
      } else if (!how.skipped) {
        soundService.playIncorrect();
      }
      if (result.earned) setPointsThisSitting((n) => n + 1);

      const cat: Category = answered.category;
      const log: QuestionAttemptLog = {
        id: `att_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`,
        questionId: answered.id,
        category: cat,
        difficulty: answered.difficulty,
        questionText: answered.tossup,
        userAnswer: how.skipped ? '' : answer,
        acceptableAnswers: answered.answers,
        isCorrect: result.correct,
        earned: result.earned,
        buzzPercentage: buzzPercent,
        timestamp: Date.now(),
        wasSkipped: !!how.skipped,
      };
      setRecord((prev) => {
        const s = prev.stats;
        const prevCat = s.byCategory[cat] || { answered: 0, correct: 0 };
        const streak = result.correct ? s.currentStreak + 1 : 0;
        const buzzed = !how.skipped;
        const totalBuzzes = s.totalBuzzes + (buzzed ? 1 : 0);
        return {
          stats: {
            ...s,
            totalAnswered: s.totalAnswered + 1,
            totalCorrect: s.totalCorrect + (result.correct ? 1 : 0),
            currentStreak: streak,
            bestStreak: Math.max(s.bestStreak, streak),
            totalBuzzes,
            averageBuzzPercentage: buzzed
              ? Math.round((s.averageBuzzPercentage * s.totalBuzzes + buzzPercent) / totalBuzzes)
              : s.averageBuzzPercentage,
            byCategory: {
              ...s.byCategory,
              [cat]: { answered: prevCat.answered + 1, correct: prevCat.correct + (result.correct ? 1 : 0) },
            },
          },
          history: [log, ...prev.history].slice(0, 300),
        };
      });
      setGameStage('result_tossup');
    },
    [settings.confettiEnabled, stopCountdown, stopTypewriter]
  );
  finishRef.current = finish;

  const buzz = useCallback(() => {
    if (stateRef.current.gameStage !== 'reading_tossup') return;
    stopTypewriter();
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
    soundService.playBuzzer();
    setGameStage('buzzed_tossup');

    let left = settings.timerDuration || 5;
    setTimeLeft(left);
    stopCountdown();
    countdownTimerRef.current = setInterval(() => {
      left -= 1;
      setTimeLeft(Math.max(0, left));
      if (left <= 0) {
        stopCountdown();
        // Whatever was typed when time ran out is the answer, as in a match.
        finish(stateRef.current.userAnswerInput, { timedOut: true });
      } else if (left <= 3) {
        soundService.playTick();
      }
    }, 1000);
  }, [finish, settings.timerDuration, stopCountdown, stopTypewriter]);

  const submitAnswer = useCallback(() => {
    if (stateRef.current.gameStage !== 'buzzed_tossup') return;
    finish(stateRef.current.userAnswerInput, {});
  }, [finish]);

  const skipQuestion = useCallback(() => {
    const stage = stateRef.current.gameStage;
    if (stage !== 'reading_tossup' && stage !== 'buzzed_tossup') return;
    finish('', { skipped: true });
  }, [finish]);

  const nextStep = useCallback(() => {
    startQuestion();
  }, [startQuestion]);

  // Space to start and to buzz, N to skip or go on.
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement;
      if (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.tagName === 'SELECT') return;
      if (target.tagName === 'BUTTON' && e.code === 'Space') return;
      if (window.location.hash && !/^#\/?(arena)?$/.test(window.location.hash)) return;
      if (access.state !== 'open') return;
      const stage = stateRef.current.gameStage;

      if (e.key === 'n' || e.key === 'N') {
        e.preventDefault();
        if (stage === 'idle' || stage === 'result_tossup') startQuestion();
        else if (stage === 'reading_tossup') skipQuestion();
        return;
      }
      if (e.code === 'Space') {
        e.preventDefault();
        if (stage === 'reading_tossup') buzz();
        else if (stage === 'idle' || stage === 'result_tossup') startQuestion();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [access.state, buzz, skipQuestion, startQuestion]);

  const updateSettings = (newSettings: Partial<AppSettings>) => {
    setSettings((prev) => ({ ...prev, ...newSettings }));
  };

  const resetUserStats = () => {
    setRecord({ stats: blankStats(), history: [] });
  };

  return (
    <CertamenContext.Provider
      value={{
        access,
        home,
        record,
        settings,
        currentQuestion,
        gameStage,
        revealedText,
        fullQuestionText,
        timeLeft,
        buzzLeft,
        userAnswerInput,
        lastEvaluation,
        problem,
        pointsThisSitting,
        startQuestion,
        buzz,
        setUserAnswerInput,
        submitAnswer,
        skipQuestion,
        nextStep,
        updateSettings,
        resetUserStats,
        refreshHome,
      }}
    >
      {children}
    </CertamenContext.Provider>
  );
};

export function useCertamen() {
  const context = useContext(CertamenContext);
  if (!context) {
    throw new Error('useCertamen must be used within a CertamenProvider');
  }
  return context;
}
