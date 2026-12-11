# Website reliability audit — December 2026

This pass started from `5c557a29b13a04644b3bd6bc5333fe77ef6df722` with a clean
checkout. The bank contains 465 runnable questions: 218 EPI, 75 Blind 75,
41 Interview Cake and 131 CtCI. The inventories enumerate 2,325 solutions and
4,650 visible starter/solution snippets. Existing question corpora are unchanged.

## Changes and their evidence

The Python uniform-random-number grader failed on a correct full signed-32-bit
sampler in GitHub run `40165587768`, job `121085846668`. A fixed-seed reproduction
produced five independent 100,000-draw samples that the old overlapping-window
threshold rejected. The sampler algorithm was already correct. Dense-range
grading retains its original predicate; sparse-range grading now uses an exact
equal-pair variance bound and balanced residue/region projections. Twelve
regressions cover dense equivalence, the reproduced false failures, mathematical
moments, biased alternatives and unchanged sample/retry counts. The Python
solution explanation now explains rejection sampling with a modulo-bias
counterexample. Original framework/reference files remain unchanged.

Solution requests now have a 20-second deadline covering both response headers
and body decoding. The error offers Retry, aborts stale work and cannot replace
the editor draft. Unit tests exercise stalled headers and bodies; a real browser
holds a response until the deadline, retries and verifies unchanged drafts.

The problem library no longer filters or renders hidden question rows during
editor updates. Its catalog-derived filters are cached, while mutable progress
remains fresh. Tests cover repeated rerenders, search persistence, progress
changes and catalog replacement. This establishes avoided work rather than a
machine-independent elapsed-time improvement.

## Local validation

- 262 frontend tests, with configured coverage gates; strict TypeScript/Vite build.
- 329 backend tests, zero skipped; Release build with warnings treated as errors.
- Python 3.14.8: all 465 callable solutions, 608,461 corpus cases; all 465
  boundary groups, 894 cases; all 465 walkthroughs. No failures.
- Targeted full-range sampler boundaries: three cases in each of C#, JavaScript,
  Python, C++ and Java. The Python legacy submission path also passes all three.
- Twelve sampler-checker regressions on Python 3.12.14 and 3.14.8.
- Solution HTTP/browser checks: 11,688 HTTP assertions and 15 browser groups,
  including offline assets, recovery, independent drafts/history and backups.
- Reproducibility and content gates: 4,650 visible artifacts and 705 provided-type
  references, with no errors; the 465-question/2,325-solution clarity inventory
  and source-bound review ledger remain complete. Exactly one hidden callable
  adapter changed; every visible code string is unchanged.
- Guidance browser audit: all 465 questions rendered, 3,534 checks and 36 scenes.
- Theme browser audit: 73 checks and 56 scenes, light/dark modes, desktop,
  320-pixel mobile and native 200% browser zoom.
- Learn/Practice layout: 64 states and 1,177 checks at 1440×1000, 820×1180,
  320×740 and native 200% zoom (720×456 CSS viewport). States include long/empty
  content, loading/error, expanded panels, solution and library views. Checks
  cover clipping, overflow, unintended overlap, hit targets and keyboard access.
  Actual screenshots of desktop/mobile/zoom libraries and the mobile timeout
  state were visually inspected in addition to DOM assertions.

Reports and screenshots are retained under `.epi-runs` in the working environment;
CI publishes its own reports as workflow artifacts. Local execution used .NET
10.0.100, Node 24.22.3, Python 3.14.8, g++ 14.2 and Temurin JDK 21.0.13.1.
An initial Java check found only a JRE; its failure was retained, a JDK was
installed, and the affected check was rerun successfully.

A detached clean worktree repeats dependency installation, both production
builds, the 262 frontend and 329 backend tests, and all 11,688 solution HTTP
assertions plus 15 browser groups. Its first npm attempt could not create the
default cache under the read-only home directory; using a writable workspace
cache resolved the environment issue. A content-audit attempt made before those
dependencies were available was retained as failed evidence and rerun after
installation. These initialization failures are not counted as passing checks.

The first pushed commit's guidance workflow (`48695866649`) built successfully
and passed all 262 frontend tests, then failed installing Chromium: GitHub's
`ubuntu-latest` had advanced to Ubuntu 26.04, unsupported by the pinned Playwright
1.57 browser/dependency bundle. The four Linux browser jobs now explicitly use
Ubuntu 24.04, which that installed bundle supports. Algorithm jobs retain their
existing runner selection. Final CI must pass on the follow-up commit; this
superseded installation failure is not reported as a test pass.

## Limits

Finite statistical tests cannot prove arbitrary random-generator correctness.
Inventory, formatting and execution gates do not prove that every explanation
is maximally pedagogical or that an algorithm is correct for every possible
input. This pass specifically revised the sampler explanation; it does not claim
a new manual semantic review of all 2,325 explanations. Browser checks use
Chromium emulation, not physical devices or every browser. Windows/platform
parity and the full five-language execution matrix are verified by the final
commit's CI, separately from these local results. No deployment is performed.
