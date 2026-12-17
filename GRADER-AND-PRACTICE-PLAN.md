# EPIJudge improvement and grader validation plan

**Implementation checklist · Baseline `60895454af0c` · 465 problems · 5 languages**

Start with the reliability of **Submit**. A learner should be able to trust that an accepted answer passed meaningful tests of the published contract. Keep the existing question bank and language support. Improve interview practice once the grading evidence is dependable.

The measurements in section 1 describe the baseline commit. Sections 2–8 define acceptance criteria. The implementation record below distinguishes local evidence from open release checks. Finite testing cannot prove every program correct.

## Implementation record

The [case generator](scripts/grading_cases.py) and [shared selector](EpiJudge.Runner/GradingCases.cs) integrate all 343 previously missing argument lists and 14 additional pilot inputs. Run selects three public rows per exercise. Submit includes those rows and the full effective corpus. The original corpora remain intact.

| Collection | Base cases | Added | Effective | Python solutions accepted across local runs |
| --- | ---: | ---: | ---: | ---: |
| EPI | 406,899 | 348 | 407,247 | 218/218 |
| Blind 75 | 1,885 | 9 | 1,894 | 75/75 |
| Interview Cake | 883 | 0 | 883 | 41/41 |
| CtCI | 198,794 | 0 | 198,794 | 131/131 |
| **Total** | **608,461** | **357** | **608,818** | **465/465** |

The first local Python pass on Windows accepted 460 solutions. Focused reruns accepted the other five after fixes for UTF-8 TSV decoding, Windows line endings in both codec harnesses, byte-preserving file fixtures and the Knapsack budget. Knapsack took about 56 seconds in the passing rerun. Only that problem moved from 30 to 90 seconds. These runs span different builds. A complete matching-build audit is still required by section 5.

The [HTTP pilot](scripts/verify_grading.py) exercised 20 problem/language combinations with real submissions, starters, incorrect code, custom checks, history and progress. The Python checks additionally cover occupied ports, successful Run, 32-bit wraparound, constant output, whitespace and punctuation. The [testing guide](TESTING.md#grading-suites) lists reproduction steps.

The practice interface includes filtered review, provisional difficulty, saved notes and confidence, a timed scratch editor, debrief and review scheduling. Custom inputs and public debugging examples cover the four pilots. Activity pauses when the window is hidden, unfocused or idle for more than one minute. New history entries retain active seconds and assistance details. The Solution tab shows the interview reflection beside the published complexity. The most recent scratch draft lives in the current browser tab.

### Follow-up review

- Added positive and deliberately incorrect callable checks in all five languages for signed decimal formatting, partition node identity, list-to-tree balance and sampling across the full signed integer range. Updated the affected grading versions.
- Replaced the C++ and Java overlapping-window threshold on sparse ranges after a correct full-range sampler failed in CI. All five graders check collisions and the distribution of low bits and equal-width regions. Random sampling still carries a statistical risk of error.
- Made the Interview Cake audit call the runner directly so a signature change is caught at compile time. Updated the catalog provenance check and browser assertions for Run results.
- Extended the [negative checks](TESTING.md#grading-suites) to every collection. Exercise-specific controls, altered worker observations and stale-result comparisons are tracked separately. For Collatz, inspect the algorithm manually because all supplied test answers are true.
- Added a Chromium test that starts a mock, edits and reloads the scratch draft, checks that answers stay hidden and compares the saved reflection with the reference after ending.

**Release evidence.** Use the matching GitHub Actions run for the revision under review. Sections 4 and 5 retain the stronger targets, including individually authored wrong programs in every language and independent oracles for more contracts. A negative comparator check alone cannot establish those targets.

## Delivery order

| Priority | Milestone | What must be true before moving on |
| --- | --- | --- |
| P0 | [1. Establish the baseline](#1-baseline-and-evidence) and [2. fix the first four exercises](#2-pilot-for-four-exercises) | The known wrong answers fail real submissions. Correct answers pass in all five languages. |
| P0 | [3. Unify case selection](#3-one-case-selection-path) | The UI, runners and audit use the same identified cases for each mode. Counts and results agree. |
| P0 | [4. Validate the bank](#4-validating-every-exercise) and [5. enforce release checks](#5-release-checks-and-recovery) | Each contract has positive and negative evidence. Every outstanding exception is visible. |
| P1 | [6. Improve learning and interviews](#6-learning-and-interview-practice) | Learners can diagnose mistakes and practice without clues. |
| P2 | [7. Track retention and difficulty](#7-retention-difficulty-and-progress) | Learners can find the next useful exercise and tell when they solved it independently. |
| Independent P0 | [8. Protect local work](#8-local-startup-and-maintenance) | Starting the app leaves unrelated processes alone. Do this before expanding automated HTTP tests. |

## 1. Baseline and evidence

The review passed **329 backend and 262 frontend tests**. Five sampled Python reference submissions passed across the four collections. Four deliberately wrong submissions were also accepted and saved as Solved in a separate, initially empty test database. This targeted sample cannot estimate the error rate across the bank.

### What reaches the learner

The [boundary audit](scripts/SolutionsAudit/Program.cs#L106) builds an isolated corpus to test displayed solutions. Normal EPI [Submit](EpiJudge.Runner/ProblemCatalog.cs#L94) reads the original TSV. A successful audit of a reference answer does not establish that Submit tests the same edge case.

| Collection | Exercises | Audit rows | Distinct audited inputs | Exact inputs absent from Submit | Exercises affected |
| --- | ---: | ---: | ---: | ---: | ---: |
| EPI | 218 | 393 | 375 | 334 | 198 |
| Blind 75 | 75 | 247 | 246 | 9 | 9 |
| Interview Cake | 41 | 123 | 123 | 0 | 0 |
| CtCI 6 | 131 | 131 | 131 | 0 | 0 |
| **Total** | **465** | **894** | **875** | **343** | **207** |

**How to reproduce the inventory.** Group every row in `scripts/solutions/boundaries-*.json` by problem ID. Deduplicate the JSON argument array within each problem using sorted object keys, preserving array order, case and numeric representation after JSON parsing. Compare against the argument fields of each [EPI TSV](test_data) after its header or each collection's `cases/<id>.json` argument arrays. Use the catalog argument count, including the three [curated EPI definitions](EpiJudge.Runner/ProblemCatalog.cs#L28). Count a problem once if any input is absent.

This measures exact input overlap. An equivalent case may already cover the same rule. A matching input may still have the wrong expected outcome. Review all 343 gaps before deciding which to promote. The 894 rows include examples as well as boundary tests.

### Two checks to separate

- **Starter execution.** The [current audit](scripts/SolutionsAudit/Program.cs#L185) and [evidence checker](scripts/code_workspace/evidence.py#L289) allow a fully accepted starter to satisfy the execution check. Keep that check for build and wrapper compatibility. Add a separate assertion that an unfinished starter cannot earn Solved on Submit. Include a regression where a fabricated fully accepted starter report passes the first check and fails the second.
- **Run versus Submit.** EPI, Blind 75 and Interview Cake currently take the first three rows. [CtCI takes one](EpiJudge.Runner/CtciStagingCatalog.cs#L35). The [client promises three](epijudge.client/src/App.tsx#L626). The unchanged Python EPI Two Sum starter returned true, passed Run 3/3 and failed Submit at 176/1,005. Run should demonstrate meaningful contrasts and clearly say how many cases were checked.

## 2. Pilot for four exercises

Build a small regression suite before changing the corpora. Capture the current behavior, implement the change, and rerun the same tests against the rebuilt app. Use the exact editor signature and `callable-v1`. Keep legacy program compatibility checks.

| Exercise | Required examples and expected answers | Incorrect solution to reject |
| --- | --- | --- |
| [Count Bits](test_data/count_bits.tsv) | `0 → 0`, `7 → 3`, `-1 → 32`, `-2147483648 → 1`, `2147483647 → 31` | C# loop guarded by `x > 0` and Python `x.bit_count()`. Both passed 10,001/10,001. |
| [Parity](test_data/parity.tsv) | `0 → 0`, `13 → 1`, `-1 → 0`, `-2 → 1`, `-9223372036854775808 → 1` | Python `x.bit_count() % 2` passed 10,000/10,000. The minimum value alone does not distinguish it. Include `-1`. |
| [Exact palindrome](test_data/is_string_palindromic.tsv) | Empty string and `"a"` → true, `"Aa"` → false, `"a!a"` → true, `"a!a "` → false, `"q7x7q"` → true, plus a long near-match differing only at the center pair | Lowercasing before comparison passed 10,000/10,000. Also reject stripping punctuation or whitespace. Keep the normalization exercise separate. |
| [EPI Two Sum](test_data/two_sum.tsv) | `([],0) → false`, `([3],6) → true`, `([3],7) → false`, `([-2,1,4],2) → true`, `([2147483647],-2) → false`, `([-2147483648],0) → false` | Always true, requiring distinct indices, and wrapping the sum at 32 bits. Keep [Blind 75 Two Sum](blind75/cases/blind75_two_sum.json) distinct. It requires two different indices and accepts either order. |

**Independent expected answers.** Count ones in a fixed-width unsigned rendering, then reduce modulo two for parity. Compare a string with its exact reversal. Enumerate every pair with `i ≤ j` using wide arithmetic for EPI Two Sum. Use a separate `i < j` oracle for Blind 75. Review the table by hand before generating larger cases.

**Feasibility check completed while drafting.** The four displayed [Python implementations](workspace-code/catalog.json) agreed with these independent checks on **134,716 direct calls**. This checks the reference functions and proposed expectations. The calls bypassed the submission API, wrappers, serialization and progress storage. Those layers still need the acceptance tests below.

| Function | Reproducible input domain | Checks passed |
| --- | --- | ---: |
| Count Bits | Every integer from −32,768 to 32,767 plus both signed 32-bit extremes | 65,538 |
| Parity | Same small range plus both signed 64-bit extremes | 65,538 |
| Exact palindrome | All strings of length 0–5 over lowercase a, uppercase A, exclamation mark and space, plus `q7x7q` and 2,048 copies of a on each side of `ab` | 1,367 |
| EPI Two Sum | 252 sorted arrays of length 0–5 over −2 through 2, each with all nine targets from −4 through 4, plus the five nonempty rows above | 2,273 |

**First acceptance checklist**

1. Save all four false acceptances as executable negative controls. Each must compile or load, return a result, and fail on its named counterexample with Wrong answer. A crash, missing compiler or timeout does not count.
2. Run each of the four exercises in C#, JavaScript, Python, C++17 and Java 21. Require 20/20 displayed solutions accepted, 20/20 unfinished starters rejected on Submit and at least one meaningful wrong implementation rejected in each of the 20 combinations. Use a width-specific bug for unsigned C++ parameters.
3. Check the response, history and `GET /api/practice` after each stage. In fresh storage, a successful Run and a wrong Submit never earn Solved. A correct Submit earns it for the right language. Later mistakes preserve that historical success.
4. Show a normal case, a counterexample and a boundary case in Run. For Two Sum, include a false answer and a same-position success. The always-true starter must now fail Run as well.
5. Replace the fixed [10,001 assertion](scripts/Verify-Practice.ps1#L81) with an independently calculated expected count. Check that the required negative rows actually ran. Merely comparing two counts from the same source can miss a dropped case.

## 3. One case selection path

Build the smallest version for the first four exercises, then extend it collection by collection. Keep the upstream TSVs and collection source data intact. Use a reviewed set of additional cases and explicit Run selections. Keep the independent reference audit as a separate check.

### 3.1 Case records and policy

- Give each added case a stable ID, problem ID, typed arguments, expected value or validator, targeted rule, source, review status and visibility. Name the wrong implementation it should expose. Reference original rows by an input digest plus occurrence where duplicates are meaningful.
- For every audit gap record one decision. **Promote** a useful valid case, **covered** with the existing case ID and reasoning, **audit only** with a reason, or **blocked** by a conflicting contract. Resolve conflicts before release. Never infer validity solely from a displayed solution's output.
- Preserve all existing graded rows and their order. Append approved cases deterministically. Deduplicate additions against equivalent inputs only when the output rule and preconditions agree. Reject duplicate IDs, contradictory expectations, malformed data, unknown problems, invalid bounds and empty suites during generation.
- Store integer literals losslessly, including signed 64-bit extremes. Keep booleans, nulls, numbers and strings distinct. Validate any collection-specific encoding before converting it to a callable argument. Escape embedded tabs, line breaks and null characters in serialized fields.
- Generate the effective Submit count, ordered case IDs, selected Run IDs and a version hash from the reviewed inputs. Keep **base count** and **effective count** distinct in the catalog, UI, tests and execution reports. Never depend on the order in which files happen to be enumerated.

### 3.2 Where to integrate

| Path | Proposed change | Validation |
| --- | --- | --- |
| [ProblemCatalog](EpiJudge.Runner/ProblemCatalog.cs) and [SubmissionRunner](EpiJudge.Runner/SubmissionRunner.cs) | Select the ordered suite once per request. Pass its exact rows to C# and JavaScript. | Assert the same ID list and case totals at selection, serialization and result mapping. |
| [Python harness](EpiJudge.Runner/SubmissionRunner.cs#L236) | Read the selected, run-local TSV instead of reopening the original and slicing `[:3]`. Preserve the existing per-problem comparator and wrapper. | A synthetic row outside the original TSV must affect the verdict. Capture the real observed value when available. If the validator only reports success, label it as such instead of displaying expected output as the learner's result. |
| [Native runner](EpiJudge.Runner/NativeSubmissionRunner.cs) | Materialize the same selected TSV for C++ and Java. Retain the signature header, void-result rules and explanation column. Replace the independent `Take(4)` selection. | Round-trip negative words, quoted strings, tree nulls and mutation cases through both native frameworks. Verify result numbers map back to the selected rows. |
| [Blind 75](EpiJudge.Runner/Blind75Catalog.cs), [Interview Cake](EpiJudge.Runner/InterviewCakeCatalog.cs), [CtCI](EpiJudge.Runner/CtciStagingCatalog.cs) | Use the same selection rules with their own JSON formats and validators. Keep CtCI's original count check before merging. Verify the merged count separately. | Preserve state sequences, object identities, stream observers and valid alternative outputs. Confirm CtCI's visible count matches its UI. |
| [Submission service](EpiJudge.Web/SubmissionService.cs), [web API](EpiJudge.Web/Program.cs), [client](epijudge.client/src/App.tsx) | Return actual visible and effective totals. Show “Visible cases passed” for Run. Reserve full acceptance for Submit. | Test initial loading, Run, Submit, retries, progress refresh, history and a language change. No hidden arguments, expected values or private diagnostics appear in normal results. |
| [SolutionsAudit](scripts/SolutionsAudit/Program.cs), [callable evidence](scripts/code_workspace/evidence.py), [CtCI audit](scripts/ctci6/audit.py) | Full runs consume exactly the production suite. Explicit boundary and walkthrough runs consume only their supplied cases. Include effective suite and selection hashes in the evidence. | A changed added case invalidates earlier evidence. An isolated fixture run cannot satisfy a full Submit requirement. |

**Failure behavior.** Refuse to award acceptance if the suite is empty, a required case is missing, a worker report is truncated, result identities disagree, or a validator cannot run. Distinguish grader failure, toolchain failure, timeout, user exception and wrong output. Test each path with a controlled failure and confirm that the next good submission succeeds.

## 4. Validating every exercise

### 4.1 Review one contract at a time

For each problem, create a record linked to the [language contracts](scripts/clarity/contracts.json), statement, starter, provided types and validator. Record the allowed input domain, representation per language, required output, alternatives, mutation permissions, resource limits and a small independent way to check correctness. Resolve contradictory examples explicitly. Keep invalid-input robustness tests separate from scored cases unless the exercise defines invalid-input behavior.

| Family | Cases to include where allowed | What the checker must establish |
| --- | --- | --- |
| Integers and bits | Zero, ±1, sign bit, minimum and maximum, adjacent powers of two, overflowing intermediate sums, values around 2⁵³ | Match exact integer results. Preserve width through JavaScript, Python and native conversions. Never apply floating tolerance to integer tasks. |
| Floating point | Zero, near zero, large magnitude, values just inside and outside tolerance | Specify absolute and relative tolerances per contract. Reject unexpected NaN, infinity or wrong types. Cross-check native and managed decisions. |
| Arrays, search and intervals | Empty, singleton, all equal, duplicate extremes, first and last hit, absent key, touching and nested intervals | Compare with enumeration on small inputs. Check sortedness, multiplicity, endpoints and the exact part of any mutated array that matters. |
| Strings and codecs | Empty, mixed case, whitespace, punctuation, repeated prefixes, delimiters, long near-matches, admitted Unicode | Follow the specified bytes, code units or code points. Check round trips on fresh instances, including empty members and separators. |
| Lists and trees | Null, single node, repeated values, skewed trees, shared tails, duplicate keys, permitted cycles | Check structure and node identity when required. Detect lost nodes, accidental cycles, replacements, invalid parent links and mutation of protected inputs. Bound traversal. |
| Graphs and grids | Disconnected components, cycles, ties, isolated vertices, blocked endpoints, narrow grids | Validate a returned path edge by edge, and prove shortest distance independently if required. Accept any valid topological order. Test impossible instances too. |
| Dynamic programming, greedy and enumeration | Empty base case, multiple optima, unreachable state, negative or zero weights where valid, small counterexamples to greedy shortcuts | Exhaustively enumerate small instances. Check feasibility and objective separately. Preserve duplicates and grouping in unordered comparisons. |
| Stateful APIs and files | Repeated operations, reset, empty state, interleaved instances, blank lines, final newline, bounded reads | Compare every operation to a simple model. Verify independent instances, actual file effects and required read limits using disposable fixtures. |
| Randomness and concurrency | Singleton outcomes, zero-probability items, sparse and dense ranges, reordered workers, failure to finish | Check invariants on every observation. Use controlled choices and schedules where possible. Treat distribution and timing evidence separately from deterministic correctness. |

### 4.2 Challenge both sides of the grader

1. **Correct submissions.** Execute the displayed solution for every problem and language through [callable preparation](EpiJudge.Runner/CallableCodeCatalog.cs). Add a structurally different valid implementation or witness for each flexible validator. Examples include two valid course orders, alternative shortest paths and reversed index order in Blind 75 Two Sum.
2. **Plausible wrong submissions.** Start from a working answer and introduce one mistake at a time. Change `<=` to `<`, drop duplicates, skip the final element, reuse a forbidden index, return a copied node, mutate a protected input or reuse stale state. Each must have a known legal counterexample and an expected reason for rejection. A blank starter alone is insufficient.
3. **Check the validator itself.** Feed the same fixture valid and invalid observations that differ by one property. For example, reverse two independent courses, then violate a prerequisite. Try correct values with wrong object identities. Test the [shared comparator](EpiJudge.Runner/SubmissionRunner.cs), [Interview Cake validators](EpiJudge.Runner/InterviewCakeSubmissionRunner.cs) and [CtCI checks](EpiJudge.Runner/CtciStagingGrader.cs) directly and through a real worker.
4. **Independent generation.** Exhaust small domains where practical. For example, generate every sorted array of length 0–5 over `{-2,-1,0,1,2}` and targets −4 through 4. Compare EPI Two Sum against the pair enumeration from section 2. Generate exact palindromes and one-character changes. Preserve stated constraints when shrinking failures.
5. **Cross-language checks.** Replay shared legal inputs in all five languages. Compare each answer with the independent oracle or witness rule. Document intentional signature differences. Agreement among five ports of the same algorithm alone cannot establish correctness.
6. **Reproduce and retain failures.** Save the generator version, seed, smallest failing example, expected rule and offending implementation. Add that example to a permanent regression. Reduce generated suites to informative rows for regular Submit so routine practice stays responsive.

### 4.3 Cases that need special treatment

- **Random exercises.** Reuse [RandomJudge](EpiJudge.Runner/RandomJudge.cs) and the [random checker regressions](scripts/solutions/test_random_checker.py). Check range, multiplicity and impossible outcomes first. For small domains, enumerate injected choices. For statistical checks, predeclare sample counts, retry policy and false-rejection budget across a complete submission. Replay known-good generators and constant, cyclic, biased and restricted-range controls. Report failures and uncertainty by language. Never rerun until green.
- **Concurrency and performance.** Exercise deterministic schedules where supported, plus repeated stress runs with bounded time. Check ordering, completion and operation counts. Separate compiler startup from solution time. Use explicit read or operation budgets where the contract requires them. Record time trends against the same machine and toolchain. A fast small example cannot establish asymptotic complexity.
- **Unobservable requirements.** Flag the limitation when output alone cannot distinguish a shortcut, such as always returning true on the tested Collatz range. Do not invent a false expected value. Use a meaningful observable property if the existing API allows it. Otherwise mark the requirement for manual explanation and exclude it explicitly from claims of automatic verification.

## 5. Release checks and recovery

### 5.1 Order of work

| Batch | Scope | Evidence to collect |
| --- | --- | --- |
| A | Four pilot exercises, startup protection and Submit regressions | Before and after verdicts, failing case IDs, 20 problem/language pairs, API and saved progress |
| B | Remaining EPI gaps and nine Blind 75 gaps | Decisions for all 343 missing inputs. Prioritize signed arithmetic, string handling, strict BST ordering, pointer reuse, codecs, median overflow and state sequences. |
| C | Remaining contracts across all four collections | One reviewed record per exercise. Extend existing [Blind 75](scripts/Blind75Audit), [Interview Cake](scripts/interviewcake/Audit) and [CtCI](scripts/ctci6) checks. Include exercises with perfect input overlap. |
| D | Shared evaluator, release build, browser and persistence | Full matrix below, production UI checks and restore tests. Recheck every dependent batch after a shared runner change. |

A pilot pass qualifies only those four exercises. Keep the earlier checks running for the rest of the bank throughout the rollout. Review in batches of related problems so a failing case has an identifiable owner and contract.

### 5.2 Repeatable checks

These **existing** commands are starting points from the repository root. They check displayed answers, starter execution and separate boundary fixtures. They do not yet run the proposed wrong-answer suite. Use a disposable checkout or unique report names for concurrent work.

```powershell
./Test.ps1
$ids = 'count_bits,parity,is_string_palindromic,two_sum'
foreach ($language in 'csharp', 'javascript', 'python', 'cpp', 'java') {
    dotnet run --project scripts/SolutionsAudit -c Release -- --callable --ids=$ids --language=$language --report=pilot-correct-$language
    if ($LASTEXITCODE) { throw "Solution check failed for $language" }
    dotnet run --no-build --project scripts/SolutionsAudit -c Release -- --callable --starters --ids=$ids --language=$language --report=pilot-starters-$language
    if ($LASTEXITCODE) { throw "Starter execution failed for $language" }
    dotnet run --no-build --project scripts/SolutionsAudit -c Release -- boundaries --callable --ids=$ids --language=$language --report=pilot-edges-$language
    if ($LASTEXITCODE) { throw "Boundary check failed for $language" }
}
```

**Add an end-to-end regression job.** Start a private server on an OS-assigned loopback port with the frontend disabled and a unique `Practice__DataDirectory`. Verify the instance and empty practice state. Fetch the current starter and displayed solution, then post Run and Submit through `/api/submissions` with the actual language and code format. Exercise the named wrong programs, valid alternatives and displayed solutions. Test the same cases through the runner directly to isolate API or storage problems. Dispose only the test instance and its files.

- **Every change.** Run fast backend and client tests, check generated counts and contract coverage, then run the pilot and changed exercises in all affected languages. Include tests where the evidence file is missing a row, duplicated, stale or claims success after timeout.
- **Shared runner change or release.** Extend [callable CI](.github/workflows/callable-code.yml) and [solutions CI](.github/workflows/solutions.yml) with five language partitions. Run the full bank, invalid implementations, boundary cases and walkthroughs. Keep [Windows HTTP and storage checks](.github/workflows/test_web.yml) and run the pilot over HTTP in all five languages. Use isolated browser tests for each collection and practice mode.
- **Deeper scheduled checks.** Rotate reproducible generation seeds for broader exploration. Save minimized failures in the permanent suite. Track cold builds and warm Run and Submit times by problem and language. Investigate regressions before raising limits.

### 5.3 Definition of done for grader validation

| Required evidence | Proposed release criterion |
| --- | --- |
| Inventory | 465/465 reviewed contracts. All 343 input gaps classified with reasons. No unresolved conflicting expectations or missing required rows. |
| Correctness | 2,325/2,325 displayed callable solutions accepted on their complete effective suites. Every designated valid alternative accepted. Zero open reproducible false rejections. |
| Negative testing | All 2,325 starters reach the intended judge and none earn Solved on Submit. At least one executable, nontrivial wrong answer per observable problem/language pair. All mandatory wrong answers rejected for the intended reason. Report exceptions by ID with counts and rationale. |
| Failure detection | Zero unexpected acceptances of known incorrect controls. Any surviving generated variant gets a counterexample, a documented equivalence proof or a visible unresolved issue that blocks the affected scope. |
| Consistency | Same logical cases and verdicts across supported languages for equivalent contracts. Correctness failures, infrastructure failures and skipped executions reported separately. Zero missing required executions. |
| User experience | UI counts agree with actual case selection. No hidden data in ordinary responses, history or backups. Drafts and existing accepted history survive upgrade, restart of the test server, export and restore. |

**Record enough to reproduce each decision.** Store problem, language, mode, role, code format, commit, toolchain, ordered case IDs, generator seed, source and composed-code hashes, corpus and rule hashes, actual totals, verdict, expected verdict and first failing case ID in test-only reports. Include the shared validator and harness in the hash. A partial run cannot replace a complete one. A newer failure overrides an older success.

**Protect existing progress.** Add a per-problem grading version to new saved attempts. Preserve previous successes as historical. Label an outdated result “Solved on an earlier version” and offer a fresh submission without replacing the draft. Never automatically run old saved code. Test the [backup validator](EpiJudge.Web/PracticeBackupValidator.cs) against existing v1/v2 backups, missing version information, round trips, duplicate imports, interrupted writes and revision conflicts.

**Rollback.** Keep the last validated case manifest and its matching application build together. If a newly added rule rejects a valid solution, reproduce it, suspend that rule's release, restore the compatible build and manifest, and retain the failing fixture. Preserve data added since upgrade. Test rollback against a disposable database copy before shipping any schema change.

## 6. Learning and interview practice

### 6.1 Learning mode

- Show a brief explanation of what Run covered. On an unsuccessful Submit, offer a small, separately authored public counterexample for the failed rule when available. Show the input, expected property, observed output and what to inspect. Preserve private cases for future attempts.
- Add custom inputs first for scalar, string and array exercises. Validate shape, limits and prerequisites before execution. Compute the expected answer only when a trusted oracle exists. Otherwise show the observed result as ungraded. Extend to structures and operation sequences after their encodings have tests.
- Keep custom checks separate from scored Submit. They must never award Solved or replace the current draft. Test invalid input, cancellation, a failed oracle, large integers and switching languages while results are displayed.

### 6.2 Interview mode

| Behavior | Proposed default | How to verify |
| --- | --- | --- |
| Selection | Choose from eligible unseen or due questions. Start on Problem with a fresh scratch draft. | No repeat within a session until eligible items run out. Show a useful empty state. Preserve the saved learning draft. |
| Clues | Hide pattern tags, topics, difficulty, hints, related reading, previous answers and solutions during the session. Keep the full requirements, examples and provided types. | Check the [library](epijudge.client/src/ProblemLibrary.tsx), statement, accessible labels, keyboard navigation, browser history and direct links. No solution request before reveal. |
| Timing | Offer 30 or 45 minutes. Measure elapsed practice time separately from program runtime. | Refresh resumes the same session. Expiry preserves work and offers review. It never submits or discards code automatically. |
| Debrief | Ask for approach, correctness reasoning, time and space costs, edge cases and a follow-up constraint before showing the reference. | Store self-assessment separately from judge results. Mark an early reveal as assisted. Show expected complexity alongside the learner's estimate. |

Keep current solution browsing in Learning mode. Add mode-specific checks beside the [existing navigation test](epijudge.client/src/App.test.tsx#L643). Verify desktop, narrow layouts, keyboard-only navigation, both themes and reload recovery.

## 7. Retention, difficulty and progress

- **Independent practice.** Keep the existing [Solved calculation](EpiJudge.Web/PracticeProgress.cs). Track session start, active minutes, language, hints viewed, solution revealed, attempts, confidence and notes separately. Distinguish accepted with assistance, accepted independently and successfully repeated later. Do not infer independence for old attempts.
- **Review queue.** Start with intervals of 1, 3, 7, 14 and 30 days. An independent success advances one step. A failure or assisted solve schedules tomorrow. Count at most one advance per problem per local day. Test with a fixed clock across midnight, daylight-saving changes, repeat submissions and imported history.
- **Difficulty.** The bank has 349 Unrated exercises and all 41 Interview Cake exercises are Medium. Calibrate against reviewed easy, medium and hard examples using insight required, implementation complexity, edge cases and expected explanation. Mark provisional ratings and keep personal difficulty separate. Never assign a rating solely from test count or execution time.
- **Library and dashboard.** Combine collection, difficulty, pattern, language, status and due-date filters. Show due today, recent mistakes, independent re-solves and weak patterns with attempt counts. Verify overlapping filters, empty results, plan order and per-language progress. Keep reading completion distinct from coding acceptance.
- **Persistence.** Extend [practice models](EpiJudge.Web/PracticeModels.cs) and [storage](EpiJudge.Web/PracticeStore.cs) with migration and backup tests before relying on new fields. Simulate offline edits, two tabs, an interrupted import, a failed save and recovery after reload.

## 8. Local startup and maintenance

1. Replace the process-name fallback in the former PortReclaimer. When a port is occupied, default to an actionable message or a new port. Only a test or launcher that owns an instance should shut it down. Verify with a disposable unrelated listener, a second EPIJudge launch and an unresponsive test instance. Neither process names nor a generic health response establish ownership.
2. Update the [root README](README.md) to include CtCI, the effective case policy and the actual meanings of Run, Submit and historical acceptance. Generate totals from the current catalog and validate them in CI.
3. Keep the [testing guide](TESTING.md) aligned with the actual release criteria. Publish a concise per-collection summary of what passed, what failed, what remains unobservable and which build was evaluated. Keep synthetic grading evidence separate from personal answers.

**First implementation milestone.** Deliver the four-exercise pilot and safe local startup with their regression tests. Review the evidence before moving to the remaining exercises.
