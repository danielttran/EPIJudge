import { expect, it } from 'vitest';
import { PracticeClient } from './practiceClient';
import { PracticeClock, drawInterview, reviewFor, recordResult, day } from './training';

it('advances once per local day, crosses daylight saving time and schedules retries tomorrow', () => {
  const start = new Date(2026, 2, 7, 23, 45);
  let review = recordResult(
    reviewFor(new PracticeClient(), 'count_bits'),
    true,
    'java',
    123,
    start,
  );
  expect(review.due).toBe('2026-03-08');
  review = recordResult(review, true, 'java', 124, start);
  expect(review.step).toBe(1);
  expect(review.successes).toBe(1);
  const tomorrow = new Date(2026, 2, 8, 23, 45);
  review = recordResult(review, true, 'java', 20, tomorrow);
  expect(review.due).toBe('2026-03-11');
  review = recordResult({ ...review, assisted: true }, true, 'java', 100, tomorrow);
  expect(review.due).toBe('2026-03-09');
  expect(review.last).toBe('assisted');
  expect(review.step).toBe(0);
  expect(recordResult(review, false, 'java', 100, tomorrow).last).toBe('retry');
  expect(day(tomorrow)).toBe('2026-03-08');
});

it('uses every eligible problem before drawing it again', () => {
  sessionStorage.clear();
  const draw = () => drawInterview(['one', 'two'], () => 0);
  expect([draw(), draw(), draw()]).toEqual(['one', 'two', 'one']);
  sessionStorage.clear();
});

it('excludes background time and caps inactivity while preserving elapsed practice on reload', () => {
  const clock = new PracticeClock(0, true, 7);
  clock.update(10000, false);
  expect(clock.seconds(200000)).toBe(17);
  clock.update(300000, true);
  expect(clock.seconds(500000)).toBe(77);
  clock.update(500000, true);
  expect(clock.seconds(500999)).toBe(77);
  expect(clock.seconds(501000)).toBe(78);
});
