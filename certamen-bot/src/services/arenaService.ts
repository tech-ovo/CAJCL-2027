/* The arena talks to the convention site's own API, with the site's own
 * sign-in. Nothing here holds a database credential: the questions, the
 * answer checking and the scores all live behind /me/certamen.
 *
 * The page is served from <site>/certamen/, the same origin as the site, so
 * the session token the site keeps in localStorage is right here, and
 * ../config.js (loaded by index.html) says where the API is. */

import { Category, DifficultyLevel } from '../types/certamen';

declare global {
  interface Window {
    CAJCL_CONFIG?: { apiBase?: string };
  }
}

const TOKEN_KEY = 'cajcl.session';

export class ArenaError extends Error {
  status: number;
  kind: string;
  constructor(message: string, status = 0, kind = '') {
    super(message);
    this.status = status;
    this.kind = kind;
  }
}

function token(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function isSignedIn(): boolean {
  return !!token();
}

async function call<T>(path: string, body?: unknown): Promise<T> {
  const base = (window.CAJCL_CONFIG && window.CAJCL_CONFIG.apiBase) || '';
  const headers: Record<string, string> = { Accept: 'application/json' };
  const auth = token();
  if (auth) headers.Authorization = `Bearer ${auth}`;
  if (body !== undefined) headers['Content-Type'] = 'application/json';

  let response: Response;
  try {
    response = await fetch(base + path, {
      method: body === undefined ? 'GET' : 'POST',
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ArenaError(
      'Could not reach the server. Check your connection and try again. ' +
        'The first request after a quiet spell can take up to a minute.',
      0,
      'network'
    );
  }
  let payload: any = null;
  const text = await response.text();
  if (text) {
    try {
      payload = JSON.parse(text);
    } catch {
      payload = null;
    }
  }
  if (!response.ok) {
    const first = payload && Array.isArray(payload.errors) && payload.errors[0];
    throw new ArenaError(
      first || (payload && payload.error) || `Something went wrong (${response.status}).`,
      response.status,
      (payload && payload.kind) || ''
    );
  }
  return payload as T;
}

export interface ChapterRow {
  school_id: number;
  chapter: string;
  correct: number;
  players: number;
  per_player: number;
  rank: number;
}

export interface ArenaHome {
  can_play: boolean;
  reason: string | null;
  person_id: number;
  first_name: string;
  chapter: string | null;
  my_school_id: number | null;
  me: { answered: number; correct: number };
  leaderboard: ChapterRow[];
}

export interface ServerQuestion {
  id: string;
  category: Category;
  difficulty: DifficultyLevel;
  tossup: string;
}

export interface ServerVerdict {
  correct: boolean;
  earned: boolean;
  answers: string[];
  explanation?: string | null;
  me: { answered: number; correct: number };
}

export const arena = {
  home: () => call<ArenaHome>('/me/certamen'),
  question: () => call<ServerQuestion>('/me/certamen/question'),
  answer: (questionId: string, answer: string) =>
    call<ServerVerdict>('/me/certamen/answer', { question_id: questionId, answer }),
};
