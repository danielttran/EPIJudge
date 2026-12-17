import type { PracticeClient } from './practiceClient';
import type { Problem } from './workspaceModels';
import ratings from './practiceRatings.json';

export function rating(problem: Problem) {
  return (ratings as Record<string, string>)[problem.id] ?? problem.difficulty;
}

export type Review = {
  notes: string;
  reflection: string;
  confidence: string;
  assisted: boolean;
  last: 'independent' | 'assisted' | 'retry' | '';
  submissions: number;
  successes: number;
  step: number;
  lastAdvance: string;
  lastDate: string;
  due: string;
  language: string;
  seconds: number;
};

const blank: Review = {
  notes: '',
  reflection: '',
  confidence: '',
  assisted: false,
  last: '',
  submissions: 0,
  successes: 0,
  step: 0,
  lastAdvance: '',
  lastDate: '',
  due: '',
  language: '',
  seconds: 0,
};

export function reviewFor(practice: PracticeClient, id: string): Review {
  try {
    const record = JSON.parse(practice.codeFor(id, 'review', '{}'));
    const review = { ...blank };
    for (const key of Object.keys(blank) as (keyof Review)[]) {
      if (typeof record[key] === typeof blank[key]) Object.assign(review, { [key]: record[key] });
    }
    return review;
  } catch {
    return { ...blank };
  }
}

export function day(date = new Date()) {
  return [
    date.getFullYear(),
    String(date.getMonth() + 1).padStart(2, '0'),
    String(date.getDate()).padStart(2, '0'),
  ].join('-');
}

export function recordResult(
  old: Review,
  accepted: boolean,
  language: string,
  seconds: number,
  date = new Date(),
): Review {
  const independent = accepted && !old.assisted;
  const advance = independent && old.lastAdvance !== day(date);
  const step = independent ? Math.max(1, Math.min(5, old.step + Number(advance))) : 0;
  const due = new Date(date);
  due.setDate(date.getDate() + ([1, 1, 3, 7, 14, 30][step] ?? 1));
  return {
    ...old,
    step,
    language,
    seconds,
    submissions: old.submissions + 1,
    successes: old.successes + Number(advance),
    last: independent ? 'independent' : accepted ? 'assisted' : 'retry',
    lastAdvance: advance ? day(date) : old.lastAdvance,
    lastDate: day(date),
    due: day(due),
  };
}

export function saveReview(practice: PracticeClient, id: string, patch: Partial<Review>) {
  practice.edit(
    id,
    'review',
    JSON.stringify({ ...reviewFor(practice, id), ...patch }),
    'legacy-v1',
  );
}

export type Interview = {
  id: string;
  language: string;
  start: number;
  minutes: number;
  code: string;
  reflection: string;
};
export function drawInterview(ids: string[], random = Math.random) {
  let recent: string[] = [];
  try {
    const saved = JSON.parse(sessionStorage.getItem('epi:interview-seen') ?? '[]');
    if (Array.isArray(saved)) recent = saved.filter((id) => typeof id === 'string');
  } catch {
    // The scratch editor also works without storage.
  }
  let pool = ids.filter((id) => !recent.includes(id));
  if (!pool.length) {
    recent = recent.filter((id) => !ids.includes(id));
    pool = ids;
  }
  const next = pool[Math.floor(random() * pool.length)];
  if (next) {
    try {
      sessionStorage.setItem('epi:interview-seen', JSON.stringify([...recent, next]));
    } catch {
      // A disabled store cannot track selections across sessions.
    }
  }
  return next;
}

export function resume(): Interview | null {
  try {
    const item = JSON.parse(sessionStorage.getItem('epi:interview') ?? 'null');
    return item &&
      typeof item.id === 'string' &&
      typeof item.code === 'string' &&
      typeof item.reflection === 'string' &&
      ['python', 'java', 'cpp', 'csharp', 'javascript'].includes(item.language) &&
      Number.isFinite(item.start) &&
      [30, 45].includes(item.minutes)
      ? item
      : null;
  } catch {
    return null;
  }
}

// Track time on the selected exercise. The interview deadline always uses wall time.
export class PracticeClock {
  private elapsed = 0;
  private last: number | null = null;

  constructor(start: number, visible: boolean, previousSeconds = 0) {
    this.last = visible ? start : null;
    this.elapsed = previousSeconds * 1000;
  }

  seconds(now: number) {
    const active = this.last === null ? 0 : Math.max(0, Math.min(now - this.last, 60000));
    return Math.min(31536000, Math.floor((this.elapsed + active) / 1000));
  }

  update(now: number, visible: boolean) {
    if (this.last !== null) this.elapsed += Math.max(0, Math.min(now - this.last, 60000));
    this.last = visible ? now : null;
  }
}
