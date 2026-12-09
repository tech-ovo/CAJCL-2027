export type Category = 'grammar' | 'mythology' | 'history' | 'culture' | 'literature';

export type DifficultyLevel = 'novice' | 'intermediate' | 'advanced';

/* A tossup as the arena holds it. The accepted answers arrive only after the
 * question has been answered (the server checks the answer). */
export interface Question {
  id: string;
  category: Category;
  difficulty: DifficultyLevel;
  tossup: string;
  answers: string[];
  explanation?: string;
}

export interface CategoryStat {
  answered: number;
  correct: number;
}

/* This device's own record of how the player is doing. The points that count
 * for the chapter are the server's, not these. */
export interface UserStats {
  totalAnswered: number;
  totalCorrect: number;
  currentStreak: number;
  bestStreak: number;
  averageBuzzPercentage: number; // Avg % of the question read before buzzing
  totalBuzzes: number;
  byCategory: Record<Category, CategoryStat>;
}

export interface QuestionAttemptLog {
  id: string;
  questionId: string;
  category: Category;
  difficulty: DifficultyLevel;
  questionText: string;
  userAnswer: string;
  acceptableAnswers: string[];
  isCorrect: boolean;
  earned: boolean; // a new point for the chapter
  buzzPercentage: number;
  timestamp: number;
  wasSkipped?: boolean;
}

export type ReaderMode = 'visual' | 'audio';

export interface AppSettings {
  readerMode: ReaderMode; // 'visual' (typewriter on screen) or 'audio' (spoken in the browser)
  readingSpeed: number; // ms per step of the typewriter
  timerDuration: number; // seconds after buzz to answer
  soundEnabled: boolean;
  confettiEnabled: boolean;
  speechRate: number; // rate for in-browser speech synthesis (0.75 to 1.5)
  selectedVoiceURI?: string;
}
