import { useEffect, useRef, useState } from 'react';
import type { PracticeClient } from './practiceClient';
import { day, drawInterview, rating, reviewFor, saveReview, type Interview } from './training';
import { patternTags } from './problemGuidance';
import { collectionName } from './collections';
import { getStarterCode, LANGUAGES, type Problem, type Result } from './workspaceModels';
import type { CodeFormat } from './practiceModels';
import './training.css';

type Props = {
  problem: Problem;
  problems: Problem[];
  practice: PracticeClient;
  language: string;
  interview: Interview | null;
  onInterview(value: Interview | null): void;
  onSelect(id: string): void;
  onClose(): void;
  busy: boolean;
};

export function Timer({ session }: { session: Interview }) {
  const [now, setNow] = useState(Date.now);
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);
  const left = Math.ceil((session.start + session.minutes * 60000 - now) / 1000);
  return (
    <>
      {left <= 0
        ? 'Time up · Review'
        : Math.floor(left / 60) + ':' + String(left % 60).padStart(2, '0') + ' · Finish'}
    </>
  );
}

export function TrainingPanel({
  problem,
  problems,
  practice,
  language,
  interview,
  onInterview,
  onSelect,
  onClose,
  busy,
}: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    dialog.current?.showModal();
  }, []);
  const [status, setStatus] = useState('');
  const [collection, setCollection] = useState('');
  const [pattern, setPattern] = useState('');
  const [level, setLevel] = useState('');
  const [acceptedLanguage, setAcceptedLanguage] = useState('');
  const [minutes, setMinutes] = useState(30);
  const [more, setMore] = useState(12);
  const current = reviewFor(practice, problem.id);
  const records = problems.map((p) => ({
    p,
    r: reviewFor(practice, p.id),
    progress: practice.progress[p.id],
  }));
  const today = day();
  const due = (r: typeof current) => !!r.due && r.due <= today;
  const rows = records
    .filter(
      ({ p, r, progress }) =>
        (!level || level === rating(p)) &&
        (!collection || collection === (p.collection ?? 'epi')) &&
        (!pattern || patternTags(p.id).includes(pattern)) &&
        (!acceptedLanguage || progress?.acceptedLanguages.includes(acceptedLanguage)) &&
        (!status ||
          (status === 'due'
            ? due(r)
            : status === 'new'
              ? !progress
              : status === 'retry'
                ? r.last === 'retry' || r.last === 'assisted'
                : status === progress?.status)),
    )
    .sort(
      (a, b) => Number(due(b.r)) - Number(due(a.r)) || b.r.lastDate.localeCompare(a.r.lastDate),
    );
  const eligible = rows.filter(({ progress, r }) => !progress || due(r));
  const weak = new Map<string, number>();
  for (const { p, r } of records) {
    if (r.last === 'retry' || r.last === 'assisted')
      for (const tag of patternTags(p.id)) weak.set(tag, (weak.get(tag) ?? 0) + r.submissions);
  }
  function start() {
    const id = drawInterview(eligible.map(({ p }) => p.id));
    const p = eligible.find(({ p }) => p.id === id)?.p;
    if (!p) return;

    onInterview({
      id: p.id,
      language,
      minutes,
      start: Date.now(),
      code: getStarterCode(p, language),
      reflection: '',
    });
    onSelect(p.id);
    onClose();
  }
  return (
    <dialog className="training-dialog" ref={dialog} aria-label="Practice tools" onCancel={onClose}>
      <header>
        <strong>{interview ? 'Interview review' : 'Practice tools'}</strong>
        <button onClick={onClose}>Close</button>
      </header>
      {interview ? (
        <section>
          <h2>{problem.title}</h2>
          <p>
            Explain your approach and why it works. State the time and space costs, an edge case and
            how you would adapt to a new constraint.
          </p>
          <textarea
            aria-label="Interview reflection"
            maxLength={5000}
            value={interview.reflection}
            onChange={(e) => onInterview({ ...interview, reflection: e.target.value })}
          />
          <p>
            Ending restores your learning draft. Submitted code stays in History. Your last
            interview draft stays in this tab.
          </p>
          <button
            className="training-primary"
            disabled={busy}
            onClick={() => {
              try {
                sessionStorage.setItem('epi:last-interview', JSON.stringify(interview));
              } catch {
                if (!confirm('Could not save this scratch draft. End anyway?')) return;
              }
              saveReview(practice, problem.id, {
                reflection: interview.reflection,
              });
              onInterview(null);
              onClose();
            }}
          >
            End interview
          </button>
        </section>
      ) : (
        <>
          <section>
            <h2>{problem.title}</h2>
            <p>
              {current.submissions} graded attempts · {current.successes} independent days{' '}
              {current.last && ' · ' + current.last}{' '}
              {current.language &&
                ' · ' + current.language + ' · ' + Math.ceil(current.seconds / 60) + ' active min'}
              {current.due && ' · Next review ' + current.due}
            </p>
            <label>
              Notes and complexity estimate
              <textarea
                maxLength={9000}
                value={current.notes}
                onChange={(e) => saveReview(practice, problem.id, { notes: e.target.value })}
              />
            </label>
            <label>
              Confidence{' '}
              <select
                value={current.confidence}
                onChange={(e) => saveReview(practice, problem.id, { confidence: e.target.value })}
              >
                <option value="">Choose</option>
                {['Low', 'Medium', 'High'].map((v) => (
                  <option key={v}>{v}</option>
                ))}
              </select>
            </label>{' '}
            <small>{practice.status(problem.id, 'review')}</small>
            {practice.conflict(problem.id, 'review') && (
              <div>
                <button onClick={() => practice.resolve(problem.id, 'review', true)}>
                  Use saved notes
                </button>
                <button onClick={() => practice.resolve(problem.id, 'review', false)}>
                  Keep my notes
                </button>
              </div>
            )}
            {current.reflection && (
              <details>
                <summary>Interview reflection</summary>
                <p>{current.reflection}</p>
              </details>
            )}
            <LastInterview id={problem.id} />
          </section>
          <section>
            <h2>Review queue</h2>
            <div className="training-filters">
              <select
                aria-label="Review status"
                value={status}
                onChange={(e) => setStatus(e.target.value)}
              >
                <option value="">Any status</option>
                <option value="due">Due today ({records.filter(({ r }) => due(r)).length})</option>
                <option value="new">Unseen</option>
                <option value="attempted">Attempted</option>
                <option value="retry">Retry or assisted</option>
                <option value="solved">Solved</option>
              </select>
              <select
                aria-label="Collection"
                value={collection}
                onChange={(e) => setCollection(e.target.value)}
              >
                <option value="">All collections</option>
                {[...new Set(problems.map((p) => p.collection ?? 'epi'))].map((c) => (
                  <option key={c} value={c}>
                    {collectionName(c)}
                  </option>
                ))}
              </select>
              <select
                aria-label="Difficulty"
                value={level}
                onChange={(e) => setLevel(e.target.value)}
              >
                <option value="">Any difficulty</option>
                {['Easy', 'Medium', 'Hard'].map((v) => (
                  <option key={v}>{v}</option>
                ))}
              </select>
              <select
                aria-label="Pattern"
                value={pattern}
                onChange={(e) => setPattern(e.target.value)}
              >
                <option value="">Any pattern</option>
                {[...new Set(problems.flatMap((p) => patternTags(p.id)))].sort().map((v) => (
                  <option key={v}>{v}</option>
                ))}
              </select>
              <select
                aria-label="Solved in language"
                value={acceptedLanguage}
                onChange={(e) => setAcceptedLanguage(e.target.value)}
              >
                <option value="">Any language</option>
                {LANGUAGES.map((l) => (
                  <option key={l.id} value={l.id}>
                    Solved in {l.shortLabel}
                  </option>
                ))}
              </select>
            </div>
            {weak.size > 0 && <p>Patterns to revisit · attempts on missed or assisted problems</p>}
            {[...weak]
              .sort((a, b) => b[1] - a[1])
              .slice(0, 3)
              .map(([tag, n]) => (
                <button
                  key={tag}
                  onClick={() => {
                    setPattern(tag);
                    setStatus('retry');
                  }}
                >
                  {tag} · {n}
                </button>
              ))}
            <h3>Mock interview</h3>
            <p>
              Random unseen or due problem from these filters. A fresh editor hides hints, patterns
              and answers. Your learning draft stays separate.
            </p>
            <select
              aria-label="Interview length"
              value={minutes}
              onChange={(e) => setMinutes(Number(e.target.value))}
            >
              <option value="30">30 min</option>
              <option value="45">45 min</option>
            </select>{' '}
            <button
              className="training-primary"
              disabled={busy || !eligible.length}
              onClick={start}
            >
              Start interview
            </button>
            {!eligible.length && <p>No unseen or due questions match. Broaden your filters.</p>}
            <h3>{rows.length} matching exercises</h3>
            {rows.slice(0, more).map(({ p, r }) => (
              <button
                className="training-row"
                key={p.id}
                disabled={busy}
                onClick={() => {
                  onSelect(p.id);
                  onClose();
                }}
              >
                <span>
                  {p.title}
                  <small>
                    {collectionName(p.collection)} · {rating(p)}
                    {p.collection !== 'blind75' ? ' (provisional)' : ''}
                  </small>
                </span>
                <span>
                  {due(r) ? 'Due' : r.last || 'Practice'}
                  <small>{r.due}</small>
                </span>
              </button>
            ))}
            {rows.length > more && (
              <button onClick={() => setMore(more + 20)}>More exercises</button>
            )}
          </section>
        </>
      )}
    </dialog>
  );
}

function LastInterview({ id }: { id: string }) {
  try {
    const last = JSON.parse(sessionStorage.getItem('epi:last-interview') ?? 'null');
    if (last?.id === id && typeof last.code === 'string')
      return (
        <details>
          <summary>Last interview draft</summary>
          <pre>{last.code}</pre>
        </details>
      );
  } catch {
    /* The scratch draft is only available during this browser session. */
  }
  return null;
}

const custom: Record<string, string> = {
  count_bits: '[-1]',
  parity: '[-1]',
  two_sum: '[[3], 6]',
  is_string_palindromic: '["Aa"]',
};
const guidance: Record<string, string> = {
  count_bits: 'Inspect all 32 bits, including the sign bit.',
  parity: 'Count the bits in the full 64-bit word.',
  two_sum: 'The same array index can be used twice.',
  is_string_palindromic: 'Compare each character with its mirror, including case.',
};
export function CustomCheck({
  retry = false,
  id,
  code,
  language,
  codeFormat,
}: {
  id: string;
  code: string;
  language: string;
  codeFormat: CodeFormat;
  retry?: boolean;
}) {
  const [input, setInput] = useState(custom[id]);
  const [detail, setDetail] = useState('');
  const [active, setActive] = useState<AbortController | null>(null);
  const request = useRef<AbortController | null>(null);
  useEffect(() => {
    setDetail('');
    setActive(null);
    return () => request.current?.abort();
  }, [code, language, codeFormat]);
  if (!custom[id]) return null;
  async function check() {
    const controller = new AbortController();
    request.current = controller;
    setActive(controller);
    setDetail('');
    try {
      const response = await fetch('/api/practice/check', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-EpiJudge-Client': 'local-editor' },
        signal: controller.signal,
        body: JSON.stringify({ problemId: id, code, language, codeFormat, input }),
      });
      const result: Result & { message?: string } = await response.json();
      if (!response.ok) throw Error(result.message ?? 'Could not check input.');
      const row = result.cases[0];
      if (!controller.signal.aborted)
        setDetail(
          row
            ? result.status +
                ' · Expected ' +
                row.expected +
                ' · Observed ' +
                (row.error || row.actual || (row.passed ? 'validator passed' : 'validator failed'))
            : result.diagnostics || result.status,
        );
    } catch (e) {
      if (!controller.signal.aborted) setDetail(e instanceof Error ? e.message : 'Check failed');
    } finally {
      if (request.current === controller) setActive(null);
    }
  }
  return (
    <details className="custom-check">
      <summary>{retry ? 'Investigate a public example' : 'Try a custom input'}</summary>
      {retry && <p>{guidance[id]}</p>}
      <p>
        JSON argument array{id === 'is_string_palindromic' ? ' · ASCII only' : ''}. No progress or
        history changes.
      </p>
      <textarea
        aria-label="Custom arguments"
        maxLength={12000}
        value={input}
        disabled={!!active}
        onChange={(e) => {
          setInput(e.target.value);
          setDetail('');
        }}
      />
      <button onClick={() => (active ? active.abort() : void check())}>
        {active ? 'Cancel' : 'Check input'}
      </button>
      {detail && <p role="status">{detail}</p>}
    </details>
  );
}
