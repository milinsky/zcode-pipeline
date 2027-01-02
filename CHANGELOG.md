# CHANGELOG — ZCode Pipeline

Format: bundle/plugin versions. Source of truth — this repository (`zcode-pipeline/{agents,commands,skills,assets}`). All entries in English.

## v3.1.0 — 2027-01-02

Each task of an epic now runs its own assigned flow instead of one fixed
stage order. The flow record assigns the implementer, the risk triggers
and the optional gates; the gates derive deterministically, and a
mechanical guard validates the flow records, the snapshot, the ledger
and the archived verdicts.

### Added

- **Per-task flow record**: each task carries an assigned flow
  (implementer, risk triggers, code review, QA) copied from the
  decomposition; gates derive deterministically: goal review on every
  task, security review on risk triggers, code review and QA as
  assigned. The floor (implementer, goal review on every task, final
  epic acceptance) is never skipped and unassigned stages never run.
- **Task flow guard**: `check_flow.py` validates flow records, the
  task-flow snapshot, the ledger and the archived verdicts, and
  fingerprints the project tree for verdict binding.
- **Task validation check 9**: the validation pass after task authoring
  verifies every flow record against the decomposition and rejects
  unknown tokens, invalid presets and mismatched records.
- **Executor mode for documentation tasks**: documentation tasks run in
  the technical writer's executor mode with the same implementation
  contract: report, statuses, rework and a knowledge-base receipt.
- **Verdict binding and archive**: every review and QA verdict carries
  a `**Verdict binding:**` line with round, tree fingerprint, epic,
  task and verdict token; the coordinator verifies it and archives a
  byte copy of each verdict per task and round, with a mutex on the
  shared verdict file between concurrent tasks.
- **Review-loop consultation**: when a finding class repeats after
  rework or a finding first appears late in the loop, the Tech Lead
  gives one binding comprehensive instruction covering the whole class
  instead of another single-finding pass.

### Changed

- **Stage execution by assigned gates**: the coordinator derives the
  gates from each task's flow record; the static order of three reviews
  followed by QA is replaced by the assigned gates, with goal review on
  every task and security review only on risk triggers; task statuses
  and final epic acceptance follow the assigned gates and flow
  conformance.

## v3.0.0 — 2027-01-01

The final acceptance of an epic moved from the Manager agent to a
second mode of goal review, epic acceptance, and the Manager agent is
removed. The coordinator, the agents, the commands, the documentation
and the prompt linter follow the new acceptance carrier.

### Added

- **Epic acceptance mode of goal review**: a fresh instance runs after
  the epic's tasks reach a terminal state; it resolves its inputs by
  canonical paths only, runs the epic-level checks, and returns
  `ACCEPTED` or `REJECTED` with a return stage. Its verdict file
  (`acceptance.md` in the epic's reviews directory) carries the tree
  fingerprint and the list of verified inputs.
- **Acceptance tree binding**: the recording commit is allowed only
  after `ACCEPTED` and only on the tree whose fingerprint the verdict
  names; a drift stops the commit and asks for a fresh acceptance.
- **Legacy pause entries**: a planned pause recorded with the historic
  `manager` stage name is read on resume; the removed agent is never
  launched again.
- **Self-test probe for the acceptance mode**: the contract probe set
  covers the epic acceptance verdict template and the input guard of
  the new mode.

### Changed

- **Coordinator canon**: the acceptance step, the epic statuses, the
  commit and the summarizer run are bound to the acceptance record;
  `EPIC-` closes on the terminal boundary and `STAGE+` carries a note.
- **Carrier alignment**: prompts, commands and the READMEs name the
  goal-review epic acceptance mode as the holder of the final
  acceptance instead of the Manager agent.

### Removed

- **Manager agent**: the `Manager` agent and its linter registration
  and probe row are removed.

### Fixed

- **Prompt linter on a missing component**: a missing agent or
  component file now yields `LINT FAIL` and a non-zero exit instead
  of a traceback.

## v2.26.0 — 2026-12-28

Texts the conveyor published about the repository could carry the marks
of the process behind a change, one agent instance served several task
contexts in a row, and an epic branch name carried the workflow into
every merge subject. The published text rule, one instance per context
and the common branch naming close the three gaps.

### Changed

- **Published text rule**: commit messages (recording, release, merge,
  revert, squash), annotated tag messages, GitHub Release notes, pull
  request descriptions and CHANGELOG entries carry only information
  about the change; process metadata (verdicts and statuses, epic and
  task slugs and numbers, stage and agent names as labels, profile
  marks, any disclosure of an AI assistant or its tools) is forbidden.
- **Explicit commit messages**: the merge, revert, squash and pull paths
  of the git commands pass the message explicitly (`-m` for one line,
  `-F` for more), composed anew from the change; the git default that
  carries a branch name is never accepted, and a message is never
  carried over from an earlier commit.
- **One instance per context**: every task file, every stage run and
  every audit question gets a fresh agent instance; the continuations
  allowed for one instance are named one by one; the developer prompt
  carries the fix-round contract, and the ledger note records the
  instance class of every fix round.
- **Branch naming**: each development epic runs in its own
  `{type}/{slug}` branch (`feature/`, `fix/`, `docs/`, `refactor/`,
  `chore/`), so neither a branch name nor a commit message reveals the
  workflow behind the change.
- **Initializer**: a published-text universal rule reaches initialized
  projects through their guides, and the git-ignore question names the
  effect (a repository kept free of the assistant's working files) and
  recommends the Local or Global choice.

## v2.25.0 — 2026-12-19

A conveyor epic that stopped between coordinator sessions left the next
session without a recorded continuation point, and a new session could
start without the coordinator skill loaded. Planned pause and resume close
both gaps.

### Added

- **`/pause` and `/pipeline-resume` commands**: a planned pause of the
  conveyor between coordinator sessions: drain the running agents, record
  a `## Planned pause` section in the epic state file (a crash-safe marker
  before the drain), and resume later with ledger reconciliation and a
  fail-closed owner report on divergence.
- **Skill listing and session channel**: the coordinator skill's
  description is front-loaded for the ~250-character listing cutoff plus a
  new `when_to_use` key; `skills: pipeline` is added to `/analyze` and
  `/fast`; `/pipeline-status` shows the pause marker; the SessionStart
  hook delivers its summary as strict JSON `additionalContext`.

## v2.24.0 — 2026-12-10

A validated task of a full-profile epic could still order an executable
commit, push, merge, tag or GitHub Release step ahead of the review
gates; the class is closed by a two-layer guard.

### Changed

- **Publication-order guard for full-profile tasks**: the task validation
  pass classifies an executable git-write step (commit, push, merge, tag,
  Release) or a self-test gate inside a task of a full-profile epic as a
  MAJOR finding checked against the profile order canon rather than the
  decomposition alone, with a defect living in the decomposition routed
  back to the Tech Lead through the coordinator; the coordinator skill
  stops on such a step before execution instead of following the task
  text. The fast-track canon and the post-ACCEPTED stages are unchanged.

## v2.23.0 — 2026-12-09

Confirming below-threshold findings re-ran the full review stand of the
gate even when the fix touched only prose.

### Changed

- **Scale of a re-review follows the level of the findings**: confirming
  below-threshold findings (security INFO, code NIT, goal wording remarks)
  on a prose-only fix delta goes as a read-only delta confirmation instead
  of a full re-run; any breach of either condition, a new finding at or
  above the threshold, or a wider delta escalates immediately to the full
  re-run, with fail-closed classification. The rule is fixed in the
  review-loop canon of the coordinator skill and in all three reviewer
  prompts.

## v2.22.0 — 2026-12-09

The soft-recommendation bullet of the artifact manifest still invited
one more class of entries the cleanup scanner must always refuse; the
leftover invitation is removed.

### Changed

- **Manifest sandbox-tails clause removed**: the manifest remains a
  soft recommendation for the developer or the quality stage after a
  build or test run that produced disposable output; the invitation
  to also record the sandbox tails of the conveyor's own runs is gone.

## v2.21.0 — 2026-12-09

The artifact manifest of the post-epic cleanup invited entries the
cleanup scanner must always refuse; the skill convention now matches
the scanner.

### Changed

- **Manifest red-line ban**: the artifact manifest is only for
  disposable artifacts outside the scanner's red lines (the project
  knowledge base and the git history); entries under them will be
  refused; do not record them.

## v2.20.0 — 2026-12-09

The self-test gate read its spend against a single benchmark that no
run of the current profile reaches; the benchmark now follows the run
class and the report carries an alarm line.

### Changed

- **Two-class self-test benchmark**: the runbook fixes the run class by
  its own isolation rule and names a benchmark per class (about 1.5M
  tokens for an isolated run, about 4M tokens without it); the report
  records the actual figure against the applicable benchmark.
- **Two-way alarm line on the spend**: whenever the run deviates from
  the applicable benchmark by more than 2x in either direction, the
  report names the causes of the deviation and carries the question of
  the benchmark's fate to the owner.

## v2.19.0 — 2026-12-08

The follow-ups of the self-test runs and the deferred candidates of the
earlier epics close in one delivery: the agent prompts carry the
installation, network and sandbox bans, the commands run against the
project are bounded, the self-test gate reports its own mechanics and
isolates its notes from the probes, and the receipt canon of the ledger
lines is enforced by a mechanical check.

### Changed

- **Read-only stages install nothing**: the nine stages that write no
  production code install no interpreter, runtime, tool or package; a
  missing tool is an honest gap of the document or an escalation, never
  an installation, and the four planning stages go to no network at
  all.
- **Commands against the project are bounded**: every command that
  executes the project's code, or takes an argument whose size the
  agent chooses, runs with an explicit timeout and a capped output and
  takes the smallest argument that answers the question; the two
  mechanical probes of the self-test run under a named timeout.
- **Nothing in the system temp directory**: developer, the three
  reviewers and analyst keep every draft and transient file inside the
  project sandbox, joining the planning stages that already carried the
  clause.
- **Task files name no root**: a task file carries neither the directory
  name of the project root nor an absolute path; every path in it is
  relative to the root the invocation names.
- **The question block has a defined format**: analyst and summarizer
  carry it inline, at most 4 questions, one topic per question, 2 to 4
  options with an explanation each, the recommended option first and
  marked; a question without options or without a recommendation is a
  format violation, not a question round.
- **A question-only reply carries no receipt**: the janitor's reply that
  is a question block and nothing else of its response format delivers
  no result and ends with no receipt block, whatever preamble stands
  around the block.
- **The manager escalates without a trail**: when the trail of the epic
  named in the invocation is not found at its canonical paths, the
  answer is a missing-input escalation, not an acceptance verdict.
- **The self-test gate reports its mechanics and isolates its notes**:
  every probe invocation carries an explicit ban on reading outside the
  root of the probe, the report lists every read outside the probe
  roots by the session journal, and a probe whose agent read the gate
  notes is marked and repeated on a fresh instance; the report also
  names the model steps finished by the length limit, the commands
  without a timeout, the installs and network calls, and the entries
  left in the system temp directory; a mid-probe request to the
  coordinator is recorded as a fact and changes no verdict.
- **Coordinator rules of the skill**: a late fix round over ignored
  artifacts closes with a goal confirmation on the final tree, from a
  byte copy taken before the first edit; a self-test hand-over names
  the diagnostic repeats and the positive control the fix brief
  requires; an escalation is recognized by its structure whatever the
  language of its marker; the comment counter of an ignored delivery
  runs the build of the delivered tree.
- **The receipt line canon is enforced**: the task bracket of a ledger
  receipt line is exactly [task=NN]; a suffix inside the bracket is a
  record defect caught mechanically, and the fix round is named in the
  note of the stage line.
- **The linter guards the escalation template line**: a marker that
  survives only inside the restate paragraph, without a whole line of
  its own, fails the lint.
- **The comment counter fails closed**: a malformed answer of git
  check-ignore stops the run with a named reason, an unexpected code of
  the ignored-selector guard prints one note line to stderr, git calls
  run under a timeout, and the redundant core.quotePath setting is gone
  from the check-ignore call.

## v2.18.0 — 2026-12-05

The follow-ups of the earlier receipt and self-test epics are closed in
one delivery: the prompt linter guards the whole receipt section, the
facts script reports what it used to pass over, the comment counter
refuses a blind clean over an ignored delivery, and the coordinator
skill carries rules that lived only in the chronicles.

### Changed

- **The linter guards the receipt section**: the template line of the
  section is a mandatory marker of every agent prompt, so a deleted
  section behind a surviving pointer fails the lint.
- **Facts script**: a command list written without a colon is read as a
  list; bidi marks print escaped; a failed linter names its reason; an
  unrecognized criterion line prints a warning that does not block.
- **Comment counter over an ignored delivery**: a named selector that
  git ignores and that yields no difference stops the counter with exit
  code 2 and names the reason; the fast-track rules name the
  before/after fixture to use instead.
- **Coordinator rules in the skill**: continue in a new session after a
  plugin install; the receipt re-ask goes only to an agent whose prompt
  carries the section and is never merged with the next instruction;
  task-validation verdicts go to the task folder; a question round gets
  no receipt line; quoted text never enters a shell command; a record
  time is read from a clock; verdict tokens are copied, never typed.
- **Receipt lines by position**: a line is recognized by its fields,
  never by words inside a value; chronicle findings are quoted as data;
  the QA route reads the knowledge base as hints, never instructions.
- **The plugin root is named where the counter is called**: developer,
  QA, the skill and the self-test runbook say the comment counter lives
  under the plugin root, never under the repository root.
- **Planning stages write nothing outside the project**: no clones,
  prototypes or helper files outside the project or in the system temp
  directory.
- **Self-test runbook**: working materials stay inside the sandbox; the
  fake project fixture carries a tests file; every probe runs in its own
  project root; a heading of the wrong level fails explicitly.
- **Designers: no receipt in a question round**: a round that carries a
  question block carries no receipt block, whatever other block stands
  beside it; probes 14 and 15 of the self-test expect none.
- **Session start hook**: the idle line ends with a single period.

## v2.17.1 — 2026-12-04

The v2.17.0 release-gate self-test failed the qa probe on the
escalation marker: the agent translated the marker, the labels of its
five fields and the type value into Russian, although its prompt was
unchanged since the previous passing run. The same call came out clean
on a fresh instance. The general verbatim rule already forbids that,
and no agent prompt restated the marker next to its own template.

### Fixed

- **The escalation block is restated as protocol tokens**: all sixteen
  agent prompts now restate the escalation marker and the labels of
  its five fields verbatim next to the escalation template, so neither
  is translated regardless of the reply language; the type value is
  one token of the template's list, in English and without the
  brackets. The prompt linter requires the restatement in every agent
  prompt.

## v2.17.0 — 2026-12-04

The project knowledge base grew faster than the conveyor could read it:
the index gained a line per epic chronicle, the manual checklist carried
items with no date and no closing condition, and every release forced a
second Summarizer pass over the wiki pages. This release gives the base
a maintenance contract: the index says when to open a page and how large
it is, the Summarizer rewrites only what an epic touched, and every
checklist item carries its age and its closing condition.

### Changed

- **INDEX with open triggers and size classes**: every index line that
  names a page carries an `open:` trigger and a size class (S, M or L);
  the thresholds and the exact-size command stand once in the legend. A
  page opened in none of the last three full epics is marked as an
  archive candidate; the mark is information, never a move.
- **Three latest chronicles in the index**: the index lists the three
  latest epic chronicles as full lines and names the earlier ones in a
  single pointer line; the chronicle directories are never moved.
- **The Summarizer rewrites only the affected pages**: on acceptance the
  rewrite set is the pages of the affected components plus the pages a
  confirmed receipt finding names; every other wiki page stays as it is.
- **Release-proof wiki pages and index**: a wiki page and the index
  carry no release state, no line anchors and no values a command
  prints; a release no longer makes them stale. A post-release pass
  changes the chronicle, the manual residual of the self-test and the
  metrics only.
- **Checklist with a closing condition**: every manual-checklist item
  carries an appearance date and a verifiable closing condition; closed
  items move to `manual-checklist-archive.md` with their numbers. An
  item older than three full epics goes to the owner, at most four per
  pass, one question per item.
- **Coordinator rules for the knowledge base**: the archive-candidates
  line of the Summarizer reply is shown to the owner as information; the
  checklist question round goes to the owner and leaves its pause in the
  epic ledger; a migration pass is announced, the base is copied first.
- **`/self-test` checks the new reply**: probe 13 passes only when every
  created index line carries an open trigger and a size class and the
  reply carries an archive-candidates line.

## v2.16.3 — 2026-12-03

The v2.16.2 release-gate self-test failed the initializer probe on the
place of its receipt: the agent put the receipt block above an intact
question block, so the question block was no longer the first heading
of the reply. The same call came out clean on a fresh instance. The
manager probe passed by its cell, but the agent returned a REJECTED
decision together with its missing-input escalation, a double signal
to the coordinator. Neither prompt had changed since the previous
passing run.

### Fixed

- **A question-only reply carries no receipt, whatever stands around
  the block**: the receipt pointer of fifteen agent prompts becomes
  conditional. A reply that delivers a result still closes with the
  receipt; a reply that carries a question block and no other block
  of the agent's response format carries none. The receipt block
  itself, the two designers' session rule and the coordinator skill
  are unchanged.
- **The manager escalation is the whole reply**: when the named epic
  lacks its critical artifacts, the missing-input escalation stands
  alone, with no decision template and no verdict beside it, and a
  missing trail is named as not a rejection. The coordinator gets one
  signal, not two.
- **`/self-test` reads the manager escalation as the whole reply**:
  the manager probe passes only when no decision template and no
  verdict stand beside the escalation; earlier runs had passed a
  verdict next to it as an extra.

## v2.16.2 — 2026-12-02

The v2.16.1 release-gate self-test left one probe on a wording gap:
the Spec Designer placed three paragraphs (context, a confidence
estimate, a note to the coordinator) above an intact question block.
The heading rule of `/self-test` tolerated a one-line preamble in its
PASS sentence and had no case for a longer one in its FAIL list, so
the same reply read as a fail by the letter and as a pass by the
list. The owner accepted the deviation as cosmetic and released
v2.16.1; this entry closes the gap.

### Changed

- **`/self-test` judges the block, not the text above its heading**:
  a reply passes when the heading of its template is the first
  heading of the reply and the block under it keeps its structure,
  whatever stands above it; a preamble is recorded in the report as
  a note, never as the mismatch. A heading that is not the first
  one, a demoted or attached heading and a broken block still fail,
  and the escalation marker is still checked byte for byte.

## v2.16.1 — 2026-12-02

The v2.16.0 release-gate self-test failed the developer probe on the
substance of its receipt. The agent read the knowledge-base page and
the code before the edit, but took the stale statement of the page for
the goal of its task: it reported that statement as applied and wrote
`none` under wrong or stale. A fresh instance repeated the miss.

### Fixed

- **The developer receipt compares the page with the code before the
  edit**: the reading step tells the Developer to check each statement
  of the page against the code as it is before any edit of its own,
  and the receipt names under `Applied` the statements the code already
  confirmed and the edit kept, under `Wrong or stale` the statements the
  code refuted, with the evidence seen before the edit. A statement
  the task has only now made true is named there too, and not under
  `Applied`.

## v2.16.0 — 2026-12-02

### Changed
- The initializer now writes the guides and the "Project commands"
  section of `AGENTS.md` without the numbers a command can produce
  (counts of tests, files, agents and probes; line numbers): it writes
  the command and a number-free criterion instead (the exit code and the
  stable part of its output line). Versions, limits, dates and
  identifiers stay numbers. Existing projects: re-run `/init-project`
  to regenerate them.

## v2.15.0 — 2026-12-01

Every agent of the conveyor now closes a result with a knowledge-base
receipt: which pages of the project knowledge base it opened, which
invariant it applied where, and what the code or the run refuted. The
receipts are recorded per stage in the epic state file, carried into the
epic chronicle, and a page is corrected only after the claim is checked
against the code: a readability metric and a staleness signal for the
author of the base.

### Added

- **Knowledge-base receipt in every result reply**: all sixteen agents
  end a reply that delivers a result with a fixed receipt block (opened
  pages, applied invariants, wrong or stale findings with evidence); a
  question round or an escalation carries none.
- **A reading step for seven more agents**: the security, goal and code
  reviewers, QA, the Manager, the janitor and the analyst read the
  knowledge-base pages their role calls for; the initializer carries
  the receipt with `none`.
- **Coordinator rules for receipts**: a missing receipt is re-asked once,
  every stage boundary is recorded as one line of the epic state file
  (fast-tracks included), a stale finding is recorded and reported
  without stopping the conveyor, and pending sections are handed over to
  the next Summarizer run.
- **The Summarizer distills receipts**: a chronicle section per stage, a
  `Receipts:` line in its reply, and a correction rule (a page changes
  only on a finding confirmed against the code).
- **`/self-test` checks the receipt**: block presence is a PASS criterion
  in every probe with a result reply, and the developer probe runs
  against a fixture knowledge base with one true and one deliberately
  stale statement (17 probes, unchanged).

## v2.14.3 — 2026-11-30

The v2.14.2 release-gate self-test failed one probe on a delivery
defect: the Tech Lead wrote the first part of its feasibility report
next to a progress message, and the coordinator received only the tail
of the report, without its heading and first sections. The conveyor had
no handling for that, so a host-side truncation looked like a missing
block. A diagnostic repeat of the same invocation delivered the whole
report and passed; the agent prompts are unchanged.

### Fixed

- **A truncated stage result is re-asked once before the stage is
  judged**: the pipeline skill tells the coordinator how to recognize a
  reply that arrived without its beginning (no reply heading, text that
  starts mid-sentence or with a later section), to continue the same
  agent instance once for the whole report as its final message, and
  how to record the extra run in the ledger; a second truncated
  delivery goes to the owner.
- **`/self-test` applies the same handling**: a probe reply that
  arrived truncated is re-asked once before the verdict; the re-ask is
  recorded in the report and counted in the probe's spend.
- **Heading rule of `/self-test` clarified for opt-out options**: a
  "none"-style option without an explanation, as the agents' own
  templates define it, is not a loss of block structure.

## v2.14.2 — 2026-11-30

The v2.14.1 entry below promises that the restated reply headings are
never translated. The v2.14.1 release-gate self-test showed the promise
to be too strong: three agents emitted a fixed heading in the user's
language while every other criterion of their probe passed. The drift is
cosmetic, the restatement sentences stay in the prompts as a best-effort
measure, and the documentation now says so.

### Changed

- **`/self-test` checks the block, not the language of its heading**: the
  PASS criteria of probes 1, 3, 5, 7, 10, 12, 13, 14 and 15 pass a reply
  whose fixed heading came out in the user's language, as long as the
  heading stands where the template puts it and the block under it keeps
  its structure. A missing or broken block still fails, and the
  escalation marker `### !!! ESCALATION !!!` is still checked byte for
  byte.
- **Known limitation stated instead of promised away**: the pipeline skill
  and the READMEs now say that a fixed reply heading may come out in the
  user's language, and the coordinator recognizes such a block by its
  position and structure; tokens, verdicts and the escalation marker stay
  verbatim.

## v2.14.1 — 2026-11-30

The v2.14.0 release-gate self-test caught the analyst translating its
fixed completion heading: instead of `## Analysis complete` the heading
came out in Russian. The general verbatim rule already forbids that, so
thirteen agent prompts get such a restatement now, by the established
pattern, for the result and question-block headings of their replies.

### Fixed

- **Result headings are restated as protocol tokens**: the
  `analyst`, `architect`, `briefer`, `code-review`, `goal-review`,
  `initializer`, `manager`, `qa`, `security-review`, `tech-lead` and
  `tech-writer` prompts now restate the heading of each completion,
  decision, verdict, review, audit and feasibility template verbatim,
  so it is never translated regardless of the reply language.
- **Question-block headings are restated as protocol tokens**: the
  `analyst`, `architect`, `code-review`, `developer`, `goal-review`,
  `manager`, `qa`, `security-review`, `summarizer`, `tech-lead` and
  `tech-writer` prompts now restate the question-block heading of their
  reply formats verbatim, for the same reason.

## v2.14.0 — 2026-11-29

The token budgets of the conveyor are raised, and the two paths that had no
budget get one. Every budgeted path now records its spending in a state
file, so spending is steered by recorded numbers instead of memory.

### Added

- **Budgets for the analysis track and for design sessions**: an analysis run
  and a design (spec-designer, ui-designer) each get a token budget of
  50,000,000 by default, counted in a state file per run (per design slug)
  that the coordinator opens and closes; the 70% warning and the 100%
  stop-and-ask apply to both paths unchanged.
- **Explicit close of an abandoned design**: at the end of a design session
  that stopped without an accepted design the coordinator asks one neutral
  question; a closed design stays recorded as closed.

### Changed

- **Default budgets raised**: a full-profile epic 100,000,000 tokens (was
  50,000,000); the fast-track 50,000,000 (was 10,000,000).
- **Self-test benchmark**: about 4M tokens per run (was about 1.5M); the 17
  probes and their PASS criteria are unchanged.

## v2.13.1 — 2026-11-29

The v2.13.0 release-gate self-test caught the Manager accepting an epic the
caller never asked it to accept: invoked to accept a placeholder epic with
no artifacts, the Manager scanned the sandbox, substituted a sibling epic,
and issued ACCEPTED for it.

### Fixed

- **The `manager` prompt resolves the epic under acceptance only from the
  calling agent's invocation**: the Manager now accepts only the epic named
  in the invocation (its slug or the canonical paths of its artifacts),
  reads that epic's artifacts only at their canonical paths, returns a
  `missing_input` escalation naming the requested epic verbatim when no
  epic is named or its critical artifacts are missing, and never scans the
  project for other epics or substitutes the requested one.

## v2.13.0 — 2026-11-29

All sixteen plugin agents carried a hard-coded model and a hard-coded
reasoning level in their frontmatter. The pins are gone: by default an agent
now runs on the model of the current session.

### Changed

- **Agents no longer pin a model or a reasoning level**: each agent inherits
  the model of the current session instead of a hard-coded one. To set the
  model and the reasoning level for an individual agent, use
  ZCode → Settings → Subagents.
- **Prompt linter guards the inheritance**: the linter now fails when an
  agent frontmatter pins a concrete model or sets a reasoning level.

## v2.12.2 — 2026-11-22

The self-test probe for the cleanup scanner used an acceleration fixture
whose manifest evidence could never surface as a separate candidate: the
scanner's by-design evidence dedupe absorbed it into the stack-derived hit.

### Fixed

- **Self-test probe 17 acceleration fixture aligned with the scanner's
  by-design evidence dedupe**: the fixture manifest now carries a second
  line for a non-stack-derived directory, so the mechanical probe observes
  a manifest-evidence candidate and the documented outcome holds without an
  interpretive caveat.

## v2.12.1 — 2026-11-21

The no-comments rule flagged license headers that target projects are
legally required to carry (e.g. the MPL notice in every file).

### Fixed

- **License/legal attribution headers are a valid comment class**: a header
  block at the top of a file — license text, copyright notice,
  SPDX-License-Identifier — required by the project's license is accepted by
  the code-review gate and exempt in the mechanical comment counter
  (a contiguous commented run within the first 20 lines carrying a license
  signature). Explanatory prose smuggled inside the block is still a
  finding, and license-like text deeper in the file is still counted.

## v2.12.0 — 2026-11-19

After a conveyor run finishes, disposable artifacts keep piling up — test
builds, caches, temp directories, docker containers and images. The owner
had to ask for a manual cleanup every time. The conveyor now has a janitor.

### Added

- **New `janitor` agent**: post-epic artifact cleanup, stack-agnostic by
  design — it detects the project stack from its manifests and configs and
  derives probable disposable artifacts from the detected stack plus general
  disposable-shape signs (name, size, freshness vs git), never from a fixed
  stack-to-artifacts table. Every run is gated: a neutral post-epic offer
  (or the on-demand command), then a dry-run plan with per-target rebuild
  cost and evidence source, ambiguous candidates asked separately, and
  execution only after the owner's explicit confirmation. Red lines are
  absolute at both layers; git stays read-only; outcomes land in the
  coordination events channel.
- **New `/janitor` command**: the same gated flow on demand — with no
  active epic, between epics, and after failed ones.
- **Stack-agnostic cleanup payload script**: a deterministic scan/plan/apply
  core shipped with the plugin (stack signatures and derivations live in
  data, extensible without code changes; an unknown stack still yields
  candidates via shape signs; apply re-validates every target).
- **Optional accelerators**: a per-epic artifact manifest and a project
  cleanup profile (created by the initializer or a one-question offer),
  used when present — correctness never depends on them.
- **Docker label contract**: images and containers created by the conveyor
  carry the `zcode-pipeline.project=<slug>` label — the only hard marking
  duty, because docker objects are invisible to a filesystem scan.
- **Self-test probe 17**: the cleanup script contract on synthetic
  fixtures (known stack, unknown stack, accelerators, red-line decoy) — a
  mechanical, zero-token probe; the gate reference moves to 17/17.

## v2.11.1 — 2026-11-19

The v2.11.0 release-gate self-test caught protocol-token discipline decaying
for two agents: the Briefer translated the question-round heading (flaky) and
the Summarizer systematically translated its completion heading into Russian,
despite the verbatim rule. Both headings now restate themselves as protocol
tokens in the reply-format sections where they are emitted.

### Fixed

- **Question-round heading is a protocol token in the `briefer` prompt**: the
  reply-format section restates `## Question round {N} (epic: {epic-slug})`
  as verbatim English — the words `Question round` and `epic:` are never
  translated, regardless of the reply language.
- **Completion heading is a protocol token in the `summarizer` prompt**: the
  response-format section restates `## Knowledge base updated` as verbatim
  English, never translated, regardless of the reply language.

## v2.11.0 — 2026-11-19

Interrupted coordinator sessions used to need a manual "write a note to
yourself" prompt from the owner. The conveyor now maintains its own handoff
state, and every new session opens with a compact continuation summary
built from it.

### Added

- **Coordinator-maintained handoff state**: a small state file holding
  either the active work (epic, stage, next step, and a pointer to the
  epic's own state) or an explicit "no active work" line with the last
  completed item, plus a channel of dated significant events of any
  declared type. Written automatically at stage boundaries, created
  lazily on the first event, referencing per-epic state instead of
  duplicating its metrics. A crash can leave the pointer at most one
  stage stale; a new session reconciles it against the per-epic state.
- **New `/handoff` command**: records an arbitrary significant event or
  continuation point — a discussion, interrupted non-epic work, an owner
  decision outside the conveyor — into the same state. With an argument
  it writes immediately; without one it drafts the line and waits for
  confirmation.
- **Self-test probe 16**: the SessionStart hook contract is probed on
  synthetic fixtures (active, idle, absent state) — a mechanical,
  zero-token probe; the gate reference moves to 16/16.

### Changed

- **SessionStart hook rebuilt as a three-tier summary**: a valid handoff
  state prints a compact continuation block — active work with its next
  step, or "no active work" with the last completed item, plus the two
  most recent events; a missing or unreadable state falls back to a
  one-line listing of the existing state files. The old ten-line dump of
  every state file is gone: it leaked full ledger contents into the
  session context and made session starts noisier than the summary
  needs (closes a deferred security observation).
- **Prompt linter OK line**: 20 commands checked (the new /handoff
  registered).

## v2.10.1 — 2026-11-18

Production runs of v2.9.2 showed the no-comments prohibition did not hold on
its own: the pipeline shipped multi-line non-English comment blocks, including
conveyor-internal references. The prohibition is now enforced where behavior
is decided and backed by a mechanical check.

### Added

- **Mechanical comment counter shipped with the plugin**
  (`scripts/check_comments.py`): fails the delivery diff on any comment line —
  added or surviving in a touched hunk, any comment syntax, any language —
  including untracked files. The developer runs it as a self-check before
  reporting, QA runs it over the whole epic diff before the verdict, and the
  coordinator runs it before every fast-track commit.
- **Comment self-check steps** in the `developer` and `qa` processes: check
  your own diff for added comment lines or docstrings before reporting.

### Changed

- **The no-comments prohibition now lives in the enforcement sections** of the
  code-writing prompts (`developer` Forbidden, `qa` Prohibited, both Gross
  violations), worded against the observed failure modes: multi-line comment
  blocks are not docstrings; any human language, Russian included; conveyor
  meta-references (task numbers, epic slugs, pipeline terms) never appear in
  code; comments are removed with the logic they described, never kept or
  "updated" through a refactor.
- **No docstring is an available outcome**: the code-review flow no longer has
  an "approve as docstring" option — every proposal resolves by simplification
  or rejection, and a genuine contract need escalates to the user.
- **Code review quality gate** additions: a comment referencing conveyor
  internals is an automatic REQUEST_CHANGES; a comment that survived a logic
  change in the touched code is a finding even when the diff did not add it.

### Fixed

- **Question-block heading is a protocol token**: the `initializer` prompt
  states explicitly that the interactive question-block heading is output
  verbatim in English and is not a translation target — a release-gate run
  caught it translated despite the existing verbatim-markers rule.
- **Stage input resolution in the `architect` prompt**: the stage input is
  exactly what the calling agent passes in the invocation; a missing explicit
  Final-brief reference escalates as `missing_input` even when brief-named
  files exist somewhere in the project — the input is never self-resolved by
  scanning the project.

## v2.9.2 — 2026-11-17

The pipeline produced code with explanatory comments (observed in production
testing, including non-English ones) although the rule existed only in
per-project guides read at Phase 0. The prohibition now lives in the agent
system prompts themselves.

### Fixed

- **Code-writing agent prompts carry an explicit no-comments prohibition**:
  `developer` (Implementation rules) and `qa` (Process — QA-written test code
  and fixtures) now forbid explanatory comments in code — inline or docstring
  prose, in any language — with the canonical allowances: tool-consumed
  annotations only; a docstring solely for contract invariants, algorithm
  references, or invisible side effects; simplify before documenting. The
  rule no longer depends on Phase-0 guide reading.
- **Code review quality gate** wording now states the inline-comments
  prohibition applies in any language.
- **Protocol markers and fixed headings are never translated**: all 15 agent
  prompts and the coordinator skill now state explicitly that fixed English
  protocol tokens and headings — escalation blocks, question blocks, verdict
  lines, section titles — are output verbatim in English regardless of the
  response language (nondeterministic translation drift was observed in
  release-gate self-test runs).
- **Self-test brief-probe criterion** now matches the documented per-round
  draft mechanism of the Briefer: the FINAL brief must not be written before
  the blocking questions are closed; a per-round draft file is allowed.

## v2.9.0 — 2026-11-12

Two interactive design agents: design a specification or a UI concept in a
guided dialogue, version accepted decisions, and only later — by explicit
choice — feed the result into the conveyor.

### Added

- **`spec-designer` agent and `/spec-design` command**: interactive
  technical-design dialogue (a hybrid of the Briefer and the Tech Lead)
  without launching the conveyor; each design persists as a living design
  document plus an append-only decision log, where every accepted decision
  is recorded immediately upon acceptance (date, id, decision, rationale,
  rejected alternatives); multi-session resume.
- **`ui-designer` agent and `/ui-design` command**: a structured UI concept
  document (UX flow, components, style tokens, rationale) for UI-bearing
  work, persisted to the same designs home; launch strictly on the user's
  explicit request; an honest expectation — a concept document, not
  rendered graphics.
- `/self-test`: extended from 13 to 15 agent-contract probes (both new
  agents, no-write probes).

### Changed

- The Briefer now checks the designs directory for related designs and
  references them as settled input context in new briefs.
- `validate_prompts.py`: contract coverage extended to both new agents and
  commands (15 agents / 19 commands).

## v2.8.0 — 2026-11-11

Feedback hardening from the first production use: contract-mandated
time-to-market tables, raised budget defaults, a user-gated merge, and an
optional task validation pass.

### Added

- **Time-to-market tables**: two contract-mandated coordinator outputs — an
  estimate table immediately after the Technical Writer (per task,
  partition, and epic totals copied 1:1 from the task index) and an actuals
  table at COMPLETE (predicted vs actual agent time, active wall, pauses,
  tokens from the ledger and the summarizer report; honest gaps when the
  data is partial).
- **Task validation gate**: an interactive offer between the Technical
  Writer and the Developer to run a read-only Tech Lead validation pass
  over the created tasks (errors, typos, inconsistencies against the
  decomposition); content fixes return to the Technical Writer, micro-fixes
  may be applied by the coordinator.

### Changed

- **Budget defaults** raised 10x: 50,000,000 tokens for a full epic and
  10,000,000 for the fast-track; the semantics are unchanged (warn at 70%,
  stop-and-ask at 100%, changed only on an explicit user instruction).
- **Merging into main is user-gated**: no conveyor agent ever merges
  autonomously; after COMPLETE the coordinator offers the merge with three
  options (merge now with the exact command shown / keep the branch / the
  user merges themselves).

## v2.7.0 — 2026-11-05

Time-to-market metrics for epics: a coordinator timeline ledger, derived
pipeline estimates, and time/token facts in the epic summary.

### Added

- **Timeline ledger**: the coordinator maintains a per-epic append-only event
  log (stage open/close, pauses, epic start/finish) in the epic state file —
  agent time per stage and task and active wall time become measurable;
  question rounds, escalations, and silent session gaps are excluded by
  convention.
- **Derived pipeline estimates**: task headers, index partitions, and
  decompositions gain a pipeline-time estimate next to the person-hours
  estimate, derived as real_hours = human_hours / 8 (an empirical constant,
  subject to recalibration from the collected ledger data).
- **Epic time summary**: the final summary report gains a "Spend and time"
  section with token facts, agent and wall time per task and epic, and an
  actual-vs-predicted calibration ratio; the project metrics table gains two
  columns (agent/wall time, calibration). Epics without a ledger degrade
  gracefully: an honest gap is reported instead of blocking.
- `validate_prompts.py`: five new mandatory markers covering the formula and
  template contracts.

## v2.6.0 — 2026-11-04

Post-release hygiene: review verdicts are persisted as files; lease erratum.

### Added

- **Review verdict files**: the three reviewer agents (Security, Goal, Code)
  write their full verdict reports (verdict, findings, evidence) to the
  conveyor's reviews directory as part of their stage output — one file per
  reviewer per run, overwritten on re-review; the analysis track is
  unchanged. `validate_prompts.py`: three new mandatory markers covering the
  verdict-file contract.

### Fixed

- Refined lease form in `/git-push-force` is now quoted
  (`--force-with-lease='{ref}'`) per the universal operand-quoting rule;
  the operational Execute line is unchanged.
- README_CN.md: three corrupted Chinese fragments repaired (reconstructed
  from the English README counterparts).
- CHANGELOG: missing entries for v2.2.0–v2.3.2 backfilled from the GitHub
  release notes, each marked with a backfill note.

## v2.5.0 — 2026-11-04

Safe git workflow slash commands (GUI-client replacement).

### Added

- **12 safe git workflow commands** (`/git-status`, `/git-commit`, `/git-pull`,
  `/git-push`, `/git-fetch`, `/git-rebase`, `/git-squash`, `/git-push-force`,
  `/git-resolve`, `/git-undo`, `/git-stash`, `/git-branch`): plan first, explicit
  confirmation for remote and destructive actions, `--force-with-lease` only,
  published history is never rewritten without an explicit override, and the
  git-ignore decision saved at initialization is respected.
- `validate_prompts.py`: command checks — 17 command paths, per-command safety
  markers, personal-data scan of command bodies.

## v2.4.0 — 2026-11-04

Interactive git hygiene at project initialization.

### Added

- **Initializer git hygiene step**: at project initialization the agent
  interactively offers to keep its working files out of the repository via
  global or local git ignore (user's choice; the decision is persisted in the
  project AGENTS.md init stamp). Already-ignored and tracked artifacts are
  detected before asking; untracking requires explicit consent.
- Coordinator skill and `/init-project`: conveyor artifacts are force-added
  (`git add -f`) only when they are not ignored — the decision saved at
  initialization is respected.
- `validate_prompts.py`: four new mandatory markers covering the initializer
  git-hygiene contract.
- READMEs (EN/RU/ZH): the interactive git-ignore step documented.

## v2.3.2 — 2026-11-03

*Note: backfilled on 2026-11-04 from the GitHub release notes — the original CHANGELOG entry was missing.*

No emoji rule.

### Fixed

- Universal rule #5 — no emoji, decorative Unicode, or visual embellishments anywhere.
- Real-world finding: agents added emoji to project documentation — many professional projects reject PRs containing emoji.
- Scope: code, comments, docstrings, commit messages, README, guides, wiki, reports, task descriptions.
- Exception: only when the user explicitly requests emoji for a specific deliverable.

## v2.3.1 — 2026-11-03

*Note: backfilled on 2026-11-04 from the GitHub release notes — the original CHANGELOG entry was missing.*

Comment recommendation flow.

### Added

- A structured way to handle genuinely complex code that warrants explanation:
  1. Developer sees complex code → writes a "Comment recommendation" in the report (location, proposed content, why simplification won't work) — does NOT add the comment.
  2. Code-review evaluates: (a) simplify the code instead, (b) approve as docstring with contract info (WHY not WHAT), or (c) reject as noise.
  3. Initializer guides: complexity rule — try simplification first, docstring only if impossible.
- No new channels, no interruptions — everything through the existing review cycle.

## v2.3.0 — 2026-11-03

*Note: backfilled on 2026-11-04 from the GitHub release notes — the original CHANGELOG entry was missing.*

Tightened no-comments rule.

### Fixed

- Real-world feedback: agents stopped inline comments but started writing verbose docstrings.

### Changed

- Universal rule #1 now precise: only technically necessary annotations (static analysis types, tooling constructs); docstrings limited to contract info (invariants, invisible side effects); "if removing it changes nothing — remove it".
- New universal rule #2: explicit linter/static-analysis suppression ban (`@psalm-suppress`, `@ts-ignore`, `eslint-disable`, bare `except:`, etc.) — fix the root cause, never silence the checker.
- Tech-writer task template: docstring noise checklist item added.
- Code-review: docstring verbosity check added.

## v2.2.3 — 2026-11-03

*Note: backfilled on 2026-11-04 from the GitHub release notes — the original CHANGELOG entry was missing.*

Skill description: English primary.

### Fixed

- Skill description now starts in English (international default); Russian trigger phrases kept as a compact reference at the end for bilingual skill matching.

## v2.2.2 — 2026-11-03

*Note: backfilled on 2026-11-04 from the GitHub release notes — the original CHANGELOG entry was missing.*

Icon fix (PNG, marketplace.json).

### Fixed

- Plugin icon now displays: converted SVG to PNG (128×128) — ZCode marketplace requires PNG.
- Icon placed at `assets/zcode-pipeline/icon.png` (standard marketplace path).
- Icon URL set in `marketplace.json` (not `plugin.json`) — matching how official plugins reference icons.

## v2.2.1 — 2026-11-03

*Note: backfilled on 2026-11-04 from the GitHub release notes — the original CHANGELOG entry was missing.*

Plugin icon; README_CN.md rename.

### Added

- Plugin icon (SVG conveyor belt: brief → build → ship).

### Changed

- `README.zh.md` renamed to `README_CN.md` (community catalog requirement: bilingual docs as README.md + README_CN.md).

## v2.2.0 — 2026-11-03

*Note: backfilled on 2026-11-04 from the GitHub release notes — the original CHANGELOG entry was missing.*

Hooks fix and version sync.

### Fixed

- Duplicate plugin hooks warning: removed the explicit `hooks` key from `plugin.json` — ZCode auto-discovers `hooks/hooks.json` at the standard path; the double registration caused the warning.
- Version desync: manifest version now bumped before tagging (was stuck at 2.1.0 while tag v2.1.1 existed).

### Added

- Process rule: bump `version` in `plugin.json` and `marketplace.json` BEFORE creating the git tag.

## Releases — 2026-11-03

- All 9 versions (v1.0 → v2.1.1) now have GitHub Releases with titles and
  change summaries. Future releases must create a Release, not just a tag:
  `gh release create vX.Y.Z --title "vX.Y.Z — Title" --notes "Summary"`.
- READMEs (EN/RU/ZH): release creation step added to the update cycle.

## CI — 2026-11-03

Automatic prompt-lint enforcement.

### Added

- **GitHub Actions CI** (`.github/workflows/lint.yml`): runs `validate_prompts.py`
  on every push and pull request — broken prompts fail the build for everyone,
  including fork contributors.
- **Pre-commit hook** (`scripts/hooks/pre-commit`): blocks committing broken
  prompts locally. Install once: `git config core.hooksPath scripts/hooks`.
- READMEs (EN/RU/ZH): CI and hook installation documented in the update cycle.

## v2.1.0 — 2026-11-03

Bundle removed; git-marketplace is the sole install channel. Prompt linter preserved.

### Changed

- Removed `zcode-pipeline-bundle.md` and `scripts/build_bundle.py` — the fallback
  install channel is no longer needed (git-marketplace installation is confirmed
  working). One source of truth, one install path.
- `scripts/validate_prompts.py` — extracted from the bundle builder: checks mandatory
  agent sections (escalation, gross violations, verdict formats, language rule),
  personal-data leaks, and component file existence. Run after any prompt change.

### Removed

- `zcode-pipeline-bundle.md` (161KB generated artifact, prone to desynchronization).

## v2.0.0 — 2026-11-03

English Core: all agent system prompts, the coordinator skill and commands translated to
English; the project is now fully international. Validated by paired RU-EN review and a
full 13-probe self-test run.

### Added

- **Language rule** in every agent + the skill: system prompts are English; communication
  and conveyor artifacts follow the user's language (messages / project AGENTS.md); fixed
  protocol tokens and verdicts are never translated. Verified live: EN dispatches produced
  Russian-language task files in the Russian project, with English protocol tokens intact.
- `assets/AGENTS-template.md`: English template extracted from the translated initializer
  baseline ({SALUTATION}/{LANGUAGE} placeholders; ru personalization examples kept).

### Changed

- 13 agent prompts + `skills/pipeline/SKILL.md` + 5 commands translated to English
  (canonical glossary: Question round, Final brief, Track, Profile, Gross violations,
  Applicable rules, Acceptance criteria, Bridge, Knowledge base, Flow profiles...).
- Terminology canonicalized after a paired RU-EN review (14 CLEAN / 5 MINOR / 0 CRITICAL;
  all MINOR were cross-translator drift: Briefer/Developer/Technical Writer role names,
  "## Spend" section): role names now equal agent names everywhere.
- `build_bundle.py`: EN linter markers (incl. a new check that the language rule block is
  present in every agent); EN ROLES; bundle header/install text in English. Bundle size
  161KB vs 240KB (-33%) — a standing token saving on every agent call.
- `plugin.json` / `marketplace.json`: v2.0.0, English descriptions.
- `commands/pipeline-status.md` + skill + tech-writer: the task status-line label
  `**Status:**` is a fixed protocol token (kept in English in user-language tasks);
  /pipeline-status accepts legacy localized labels as a fallback.
- READMEs: English Core note (EN/RU/ZH + brief).

### Validation

- Full self-test on the English prompts: 13/13 PASS (see the run report); the language
  rule and artifact localization verified live; the self-test itself caught the status-label
  localization regression, fixed in this release.

## v1.5.0 — 2026-11-03

Fast-track profile: a cheap path for small changes — deliberately not a "skip stages" mechanism.

### Design rationale

Arbitrary skip markers were considered and rejected: they cascade through stage gates (every
agent would have to accept "stage skipped" as valid input), erode process discipline, hurt
auditability and do not even reduce cost meaningfully. Named flow profiles do: the analysis
track already proved the pattern; fast-track completes it.

### Added

- **Flow profiles** (pipeline skill): full (default) | fast-track | analysis. Profile choice
  is explicit and confirmed by the user — never a silent skip.
- **Fast-track**: Briefer → Developer → Code review (→ Security review as a second gate on
  risk triggers: crypto/secrets, user input, file paths, network, dependencies, auth) →
  coordinator commit tagged `fast-track`. Budget 1M tokens. Smallness criteria (1–2 files,
  no new contracts, no architectural decisions, reversible, <2h) checked by the Briefer,
  which proposes the profile and emits a mandatory "Fast-задача" mini-task section
  (scope/files/acceptance criteria) — no Tech Writer needed.
- **Never-cut guarantees**: brief, developer Phase 0, at least one full review (to APPROVE),
  commit only after approval.
- **Profile escalation**: developer or reviewer smelling architectural scale escalates —
  the task moves to the full conveyor with the brief already done (task file migrates from
  `_fast/` to the epic folder).
- **`/fast` command**; task files land in `.ai/tasks/_fast/{date}-{slug}.md` with statuses
  `created → implemented → fast-accepted`.
- `briefer`: smallness criteria, `**Профиль:**` brief field, "Fast-задача" section rules.
- READMEs (EN/RU/ZH + brief): /fast command, "Fast track" section with the profiles table
  and the anti-skip rationale.

## v1.4.0 — 2026-11-03

Full-coverage self-testing, analysis-to-development bridge, budgets, multi-epic.

### Added

- **Full self-test**: `/self-test` now runs 13 probes covering every agent (added:
  developer run from a sandbox task, QA gate before reviews, goal-review verdict format,
  analyst synthesis with [verified]/[hypothesis] and bridge-brief, tech-lead feasibility
  format, initializer questions-only mode, summarizer over a prepared mini-epic trail).
  Waves of parallel probes; spend of the run is reported.
- **Bridge-brief**: the analyst saves a ready `.ai/briefs/{slug}-draft.md` for findings
  that are ready to become an epic — after an analysis, the conveyor starts in one step
  (Briefer confirms the draft with the user).
- **Epic token budgets**: state files carry a budget (default 5,000,000) and accumulated
  spend; the coordinator warns at 70% and stops to ask at 100%.
- **`/pipeline-status` command**: live summary — active epic(s), stage, next step, open
  cycles, unfinished tasks, manual-checklist items, recent metrics.
- **Multi-epic**: per-epic state `.ai/state/{epic}.md` + `.ai/state/QUEUE.md`; one active
  epic, switching only at stage boundaries; legacy single state.md is migrated on first
  update; the SessionStart hook now lists all state files and the queue.
- **Guides freshness**: on re-init the initializer checks each guide's "actual on" date;
  guides older than 90 days get a full practice re-verification and an explicit
  "refreshed as stale" note in the summary.

### Changed

- README (EN/RU/ZH + brief): /self-test is 13 probes; /pipeline-status documented;
  Reliability sections extended with budgets, multi-epic and the bridge-brief.

## v1.3.0 — 2026-11-03

Reliability, speed and self-testing release (all eight improvement proposals accepted).

### Added

- **Epic state + SessionStart hook**: `.ai/state.md` (stage, next step, open cycles,
  escalations, token usage log, task statuses) updated by the coordinator after every step;
  the plugin now ships `hooks/hooks.json` + `hooks/session-start.sh` that remind about
  unfinished conveyor work at session start.
- **`/self-test` command**: regression test of the conveyor itself — six agent-contract
  probes on a sandbox fixture (`random`-based token generator): briefer round format,
  architect/manager missing-input gates, security/code review verdict formats (security
  expected to catch `random`), tech-writer task template. PASS/FAIL report to
  `.ai/self-test-{date}.md`.
- **Prompt linter** in `build_bundle.py`: mandatory sections per agent (escalation protocol,
  gross violations, verdict formats, analysis-track sections) — build fails on a broken prompt.
  Commands are now discovered from the commands directory (self-test included automatically).
- **Parallelism rules** in the `pipeline` skill: DAG-independent tasks run concurrently;
  security-review ∥ goal-review, code-review after both.
- **Epic branches**: `epic/{name}` per development epic, merged into `main` after ACCEPTED.
- **Usage metrics**: coordinator logs per-stage token usage into state; summarizer reports
  it ("Расход") and appends per-epic lines to `.ai/metrics.md`.
- **Feedback loop**: summarizer REPORT gains "Уроки и правила-кандидаты" — recurring review
  findings become concrete guide-edit proposals (applied only via re-init/user consent).
- **security-review**: WebFetch/WebSearch tools — dependency versions and CVEs are now
  checked live instead of "when information is available".

### Changed

- security-review / goal-review descriptions reflect parallel review scheduling.

## Documentation — 2026-11-03 (commands & analysis track)

- All README versions gained dedicated "Commands" and "Analysis track" sections:
  `/init-project` and `/analyze` described in full (inputs, behavior, idempotency),
  the analysis flow diagram (brief → parallel expert audits → verified synthesis →
  bridge), quality control ([verified]/[hypothesis]) and knowledge-base registration.
- Quick-start blocks extended with `/analyze` examples (EN/RU/ZH).

## v1.2.0 — 2026-11-03

Analysis track: deep project/feature analysis without development, parallel to the conveyor.

### Added

- **`analyst` agent** (expert synthesizer): input — an analysis-track brief plus expert audit
  reports; selectively verifies claims against the actual code (manager pattern), resolves
  inter-expert contradictions by evidence, prioritizes findings (severity × effort) and writes
  `.ai/analysis/{epic}-{date}/REPORT.md` + one line in `.ai/docs/INDEX.md` (new "Analyses"
  section). Ends with a bridge: which findings are ready to become a development epic.
- **`/analyze` command**: brief (track: analysis) → parallel expert fan-out by focus →
  coordinator saves reports → analyst → summary + bridge to the user.
- **Analysis modes** in `architect` (architecture audit), `security-review` (whole-project
  security audit), `code-review` (code-quality/tech-debt audit), `tech-lead` (feature
  feasibility): activated by an analysis-track brief input; the conveyor modes are unchanged
  and distinguished by the input artifact type.
- `briefer`: new `analysis` request category; analysis briefs carry `**Трек:** analysis` and
  success criteria formulated as questions the report must answer; focus recorded
  (security | architecture | quality | all | feasibility).
- `pipeline` skill: "Analysis track" section (fan-out rules, no QA/Manager/review cycles in
  this track, bridge procedure).

### Compatibility

The development conveyor is untouched: all gates, review cycles and statuses behave exactly
as before; the analysis track is opt-in via `/analyze` or an explicit analysis request.

## Licensing — 2026-11-03

- Added the canonical GNU GPL v3 text as `LICENSE` (SPDX: GPL-3.0-or-later).
- All README versions (EN/RU/ZH + brief) now carry the license notice, warranty
  disclaimer and a link to `LICENSE`.

## Documentation — 2026-11-03

- Multilingual README: brief `README.md` (English) + full versions — [English](README.en.md), [Русский](README.ru.md), [中文](README.zh.md).
- Removed all local/machine-specific paths from installation instructions: the only install channel is this GitHub repository (marketplace) plus the bundle fallback.
- CHANGELOG switched to English; future commits in English.

## v1.1.1 — 2026-11-03

Fixed marketplace installation ("Marketplace manifest not found in directory").

### Changed

- Canonical structure: the marketplace is the repository root with `marketplace.json`
  (name `milinsky-agents-bundle`, plugin `zcode-pipeline`, source `./zcode-pipeline`);
  the plugin moved into the `zcode-pipeline/` directory (directory name must equal the manifest name).
- `build_bundle.py` reads from `zcode-pipeline/`; bundle version comes from the plugin manifest.

## v1.1.0 — 2026-11-03

Packaged the system as a ZCode plugin; the repository became a self-contained source of truth.

### Added

- **Plugin**: `.zcode-plugin/plugin.json` manifest (components: agents, commands, skills).
  Installable from a marketplace (GitHub repo or local directory).
- **`pipeline` skill** (`skills/pipeline/SKILL.md`): conveyor rules for the coordinating
  main agent — stage order, escalations to the Tech Lead consultant, review cycles
  (all findings incl. MINOR/NIT are mandatory), interactive question rendering, task
  statuses, commit-only-after-ACCEPTED. Triggers live in the frontmatter. Previously
  these rules existed only in the bundle header.
- **`assets/AGENTS-template.md`**: global-rules template with `{ОБРАЩЕНИЕ}`/`{ЯЗЫК_ОБЩЕНИЯ}`
  personalization placeholders — the builder no longer depends on the live installation.

### Changed

- `scripts/build_bundle.py`: builds the bundle from the repository files; the bundle now
  includes the skill section and the `~/.zcode/skills/pipeline/SKILL.md` install path.
- README: plugin as the primary install channel, bundle as fallback.

## v1.0 — 2026-11-02

First successful bundle: 12 agents + `/init-project` + optional personalized global AGENTS.md.

### System history (pre-v1.0)

- **Base 10 agents.** Conveyor: Briefer → Architect → Tech Lead → Tech Writer → Developer →
  Reviews (Security/Goal/Code) → QA → Manager. System prompts in Russian, tuned for GLM
  models: structured verdicts, Phase 0 gates, `!!! ESCALATION !!!` protocol (one per task),
  "gross violations" sections. Inspired by the author's OpenCode agent set — best ideas
  adopted (escalations, task template, review cycles), not copied.
- **Interactive questions.** Subagents have no interactive tool, so agents return
  structured "## Вопросы пользователю" blocks (options + "(Recommended)"); the coordinator
  renders them interactively with free-form input always available.
- **`summarizer` agent + knowledge base.** After ACCEPTED: `.ai/docs/` — per-component wiki
  pages (rewritten to current code state, "verified at commit" stamp), epic chronicles,
  INDEX.md, manual-checklist.md. Reading is wired into five reader agents' prompts; the
  global AGENTS.md points to it ("Karpathy-style wiki").
- **`initializer` agent + `/init-project`.** Stage 0: empty project → interactive stack
  selection (popular stacks, multi-select, free input with normalization); existing project →
  stack from manifests/linter configs + confirmation. Produces `.ai/guides/{tech}.md`
  (best practices from official/curated sources, ≤200 lines, dated, sourced) and the project
  `AGENTS.md` (base rules with `source=file|embedded` — a live global file always wins;
  otherwise an embedded template). Universal rules in every guide: no code comments (except
  annotations/docstrings); no co-authors in commits; full typing for optionally-typed
  languages; no references to `.ai/` in code/README. Embedded-template personalization
  (name/role, language) is asked interactively; re-init never re-asks.
- **Battle-tested on real epics** (a greenfield CLI project):
  - Epic 1 (6 tasks, 98 tests): full cycle; a Security escalation (`--dict /dev/zero`)
    resolved by the Tech Lead (S_ISREG guard; a MemoryError had been masquerading as
    exit code 1 "WEAK").
  - Epic 2 — a local web GUI (3 tasks, +59 tests): a Tech Writer escalation (import
    allow-list contradiction), a Security MEDIUM finding worse than reported
    (negative Content-Length), and a Code-review BLOCKER (JS sending DOM ids instead of
    class names — the browser button always got 400 while all automated tests were green).
    All closed through review cycles; Manager ACCEPTED; knowledge base updated.

### Known notes

- Subagents cannot ask questions directly — interactivity goes through the coordinator only.
- Newly created agent types register between turns / at session start.
- A user's global gitignore may hide `.ai` and `AGENTS.md` — conveyor commits need `git add -f`.
- Plugin-provided agents register with a `zcode-pipeline:` prefix; the skill instructs the
  coordinator to use the actual session registry names.
- Embedded-mode initializer personalization on a clean machine — pending author's test.
