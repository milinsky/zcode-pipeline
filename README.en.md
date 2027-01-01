# ZCode Pipeline

[English](README.en.md) · [Русский](README.ru.md) · [中文](README_CN.md) · [Back to brief README](README.md)

A multi-agent development conveyor for [ZCode](https://z.ai). Since v2.0 all system prompts and coordinator rules are English (English Core), while agents communicate with users and write project artifacts in the user's language — fixed protocol tokens are never translated; a fixed heading of an agent reply is defined in English but may come out in the user's language, and the conveyor recognizes such a block by its position and structure. It turns a raw user request into an accepted, verified change through a chain of specialized subagents — with enforced briefs, architecture, decomposition, review and QA gates assigned per task, and a living knowledge base.

## Problems it solves

| LLM agents typically… | The conveyor enforces… |
|---|---|
| guess unclear requirements | **Briefer** asks interactive rounds of questions until the brief is complete; downstream agents refuse to start without it |
| skip design and jump into code | **Architect** produces a design *plus mandatory recommendations* for every following agent |
| produce vague mega-tasks | **Tech Lead** decomposes into bounded tasks with contracts; **Technical Writer** renders self-sufficient task files (inline rules, target shape, acceptance criteria) |
| claim "tests pass" without running them | **Developer** must prove every claim with actual command output; reviewers re-verify independently |
| rubber-stamp their own work | a read-only **Goal** review on every task and **Security**, **Code** and **QA** gates where the task's assigned flow includes them (Security on risk triggers), with cycles until *full* approval (even NIT-level findings must be fixed) |
| accept half-done work | **QA**, where the flow assigns it, runs real tests (and writes its own); **goal review in its epic acceptance mode** traces initial data against final artifacts and returns `ACCEPTED`/`REJECTED` |
| forget everything next session | **Summarizer** distills each accepted epic into a living wiki (`.ai/docs/`), which the next epic's agents read |
| ignore project conventions | **Initializer** pulls current best practices per stack into `.ai/guides/` and wires them into the project `AGENTS.md`; at initialization it offers to keep the conveyor working files out of the repository (global or local git ignore, user's choice) |

## How it works

```
/init-project (once per project)
      │
      ▼
Initializer → Briefer → Architect → Tech Lead → Tech Writer → Implementer
      │                                                        │
      │               assigned per-task gates, loop until full approval:
      │               Goal (every task) ∥ Security (risk) → Code, QA as assigned
      │                                                        ▼
      │                     Goal review acceptance (ACCEPTED) → Summarizer → commit
```

- The **main agent coordinates**: it dispatches subagents, renders their question blocks interactively (multi-select + free input), fixes task statuses, and is the only party allowed to commit.
- The **`pipeline` skill** holds the coordinator's rules and loads on demand ("run the pipeline", mentioning conveyor stages, or working in a project with `.ai/` artifacts).
- **Escalations**: any blocked agent emits a structured `!!! ESCALATION !!!` marker; the coordinator routes it to the Tech Lead consultant and returns the binding resolution. Max one escalation per task per agent — guessing is a process violation.
- **Stage gating** is built into every agent's prompt: no brief → no architecture; no decomposition → no tasks; no approved assigned review gates → no QA; no `ACCEPTED` → no commit.
- **Models**: by default every agent runs on the session's model; to set the model and reasoning level for an individual agent, use ZCode → Settings → Subagents.

## The 15 agents

| Agent | Role | Output / verdict |
|---|---|---|
| `initializer` | Stage 0: detect/interview the stack, gather current best practices, offer to keep the conveyor working files out of the repository | `.ai/guides/{tech}.md`, project `AGENTS.md` |
| `briefer` | Turn any raw request into a final brief via interactive questions | `.ai/briefs/{epic}-brief.md` |
| `architect` | Design the solution; recommend constraints to all followers | `.ai/architecture/{epic}-architecture.md` |
| `tech-lead` | Decompose into bounded tasks (never writes task files); resolve escalations | `.ai/decomposition/{epic}-decomposition.md` |
| `tech-writer` | Render self-sufficient task files from the decomposition | `.ai/tasks/{epic}/{NN}-{name}-{date}.md` + `INDEX.md` |
| `developer` | Implement one task exactly as specified; Phase 0 before any edit; honest verification | report + status `implemented` |
| `security-review` | Real, exploitable risks only, with evidence | `PASS / PASS_WITH_WARNINGS / FAIL / NEEDS_MORE_CONTEXT` |
| `goal-review` | Trace every acceptance criterion to proof; catch scope creep; in its epic acceptance mode — final acceptance of the epic | `GOAL_MET / GOAL_PARTIALLY_MET / GOAL_NOT_MET / NEEDS_CONTEXT`; `ACCEPTED / REJECTED` + return stage |
| `code-review` | Correctness, edge cases, conventions, diff hygiene, test integrity | `APPROVE / REQUEST_CHANGES / NEEDS_DISCUSSION` |
| `qa` | Review test coverage, run real checks, may add own tests | `QUALITY_PASSED / QUALITY_FAILED / BLOCKED` |
| `summarizer` | After ACCEPTED: distill the epic into the knowledge base | `.ai/docs/` wiki + chronicles + `INDEX.md` |
| `analyst` | Analysis track: synthesize expert audits, verify against code, prioritize | `.ai/analysis/{epic}-{date}/REPORT.md` + bridge |
| `spec-designer` | Interactive specification design outside the conveyor: guided dialogue, accepted decisions recorded immediately | `.ai/designs/{slug}/DESIGN.md + DECISIONS.md` |
| `ui-designer` | Structured UI concept document for UI-bearing work, strictly on request | `.ai/designs/{slug}/CONCEPT.md` |
| `janitor` | Post-epic cleanup of disposable build artifacts, caches and project docker objects, stack-agnostic; every run gated by a dry-run plan and the owner's explicit confirmation | coordination events (`type=janitor`) |

## Artifacts and statuses

Every project gets a `.ai/` trail: `briefs/ · architecture/ · decomposition/ · tasks/{epic}/ (+INDEX.md) · reviews/ · qa/ · designs/ · guides/ · docs/` (knowledge base: `wiki/{component}.md`, `epics/{epic}-{date}/REPORT.md`, `INDEX.md`, `manual-checklist.md`, `manual-checklist-archive.md`).

Task lifecycle: `created → in_progress → implemented → reviewed → tested → accepted | rejected`.

The wiki is authoritative-but-verifiable: pages carry a "verified at commit" stamp, and readers are told to re-check claims against actual code.

## Commands

| Command | What it does |
|---|---|
| `/init-project` | Stage 0 for a project. Empty project: interactive stack selection (popular stacks, multi-select, free-form input). Existing project: stack detected from manifests and linter configs, then confirmed. Pulls current best practices per technology into `.ai/guides/` and generates/updates the project `AGENTS.md` (base rules `source=file\|embedded`, personalization asked interactively). Interactively offers to keep the conveyor working files out of the repository (global or local git ignore, user's choice). Idempotent re-init. |
| `/analyze "<project or feature>"` | Deep expert analysis **without development**: brief (track: analysis) → parallel expert audits by focus → verified, prioritized synthesis report → optional bridge into the development conveyor. |
| `/spec-design "<topic>"` | Interactive specification design **without development**: a guided design dialogue; accepted decisions are recorded immediately; the design persists under `.ai/designs/{slug}/` (living design document + append-only decision log); resumable in a later session. |
| `/ui-design "<topic>"` | A structured UI concept document (UX flow, components, style tokens, rationale) for UI-bearing work, persisted into the same designs home; launched strictly on the user's explicit request; an honest expectation — a concept document, not rendered graphics. |
| `/self-test` | Regression test of the conveyor itself: 23 contract probes — agent contracts (response formats, stage gates, verdicts, analysis track, bridge-brief, assigned flows, verdict binding) and three mechanical checks (SessionStart hook, cleanup scanner, `check_flow.py` guard) → PASS/FAIL report in `.ai/self-test-{date}.md`. |
| `/pipeline-status` | Live conveyor status: active epic(s) from state files, current stage and next step, open review cycles, unfinished tasks, spend vs budget, recent metrics. |
| `/pause` | Planned pause of the conveyor: launch no new subagents, drain the running ones, record the planned pause in the epic state file (a crash-safe marker before the drain), and stop with a verbatim resume recipe for the next session. |
| `/pipeline-resume` | Resume the conveyor in a new session from the recorded planned pause: read the pause section, reconcile it against the ledger (any divergence goes to the owner), and continue from the resume hint. |
| `/handoff "<event>"` | Record a significant event or continuation point (a discussion, interrupted non-epic work, an owner decision outside the conveyor) into the conveyor coordination state; without an argument the command drafts the line and waits for confirmation. |
| `/janitor` | On-demand cleanup of disposable build artifacts, caches and project docker objects behind a two-step confirmation gate (dry-run plan with rebuild cost first, execution only after your explicit confirmation). |
| `/fast "<small change>"` | Fast-track profile: brief → developer → code review (security review added on risk triggers: crypto, user input, file paths, network, dependencies, auth) → commit. For small reversible edits (1–2 files, no new contracts). |
| `/git-status` | Read-only repository snapshot: branch, staged/untracked/conflicted files, ahead/behind vs upstream, recent commits — never mutates anything. |
| `/git-commit` | Plan the staging, propose a commit message (Conventional Commits or the repo's style), commit after your explicit confirmation; never force-adds ignored files. |
| `/git-pull` | Sync the branch with the strategy dictated by `pull.rebase` (never written or overridden); diverged history needs confirmation; conflicts go to `/git-resolve`. |
| `/git-push` | Publish commits after showing exactly what will be sent (commits, diffstat); explicit confirmation every time; behind the remote → `/git-pull`. |
| `/git-fetch` | Read-only remote sync (`git fetch --prune`) — updates remote-tracking refs only, the working tree is untouched; handoff to `/git-pull`. |
| `/git-rebase` | Rebase onto the default branch base via a reviewed todo plan (`GIT_SEQUENCE_EDITOR`); refuses to rewrite published history. |
| `/git-squash` | Group and squash unpushed commits into clean ones (soft reset or todo plan); already-pushed commits are refused without an explicit override. |
| `/git-push-force` | Force-push with `--force-with-lease` only, after a fresh fetch; refused on main/master without an explicit override naming the lost commits. |
| `/git-resolve` | Resolve merge/rebase conflicts: auto-resolves whitespace and import blocks only, per-hunk proposals for the rest, then runs tests and linter. |
| `/git-undo` | Undo the last change the safe way: unstage, restore, soft reset, abort a merge — each variant confirmed separately; published commits get `git revert`. |
| `/git-stash` | Stash working-tree changes under a name, then restore or drop them; pop conflicts go to `/git-resolve`, drop only after confirmation. |
| `/git-branch` | Create, rename, list or delete branches; deletion defaults to `-d` with unmerged commits shown; deleting main/master is refused. |

Natural language works too: "initialize the project", "analyze the project for…", "run the pipeline: …".

## Reliability features

- **Knowledge-base receipts**: every agent's result reply ends with a receipt — which knowledge-base pages it opened, which invariant it applied, what turned out wrong or stale; recorded per stage in the epic state file and distilled into the epic chronicle, a page is corrected only after the claim is checked against the code.
- **Per-task flows**: every task carries an assigned flow (implementer, risk triggers, code review, QA) copied from the decomposition; the gates derive deterministically — goal review on every task, security review on risk triggers, code review and QA as assigned; the mandatory task validation check (check 9) verifies the flow against the decomposition, and the `check_flow.py` guard validates records, the flow snapshot and the ledger mechanically; documentation tasks run in the technical writer's executor mode; review verdicts carry a `**Verdict binding:**` line (round, tree fingerprint, epic, task, verdict) and archived copies are kept per task and round; the floor — implementer → goal review on every task → final epic acceptance — is never cut, and unassigned stages never run.
- **Epic state file** (`.ai/state.md`): live status — stage, next step, open review cycles, token usage — updated after every step. The plugin's SessionStart hook reminds about unfinished work when a new session opens.
- **Epic branches**: each development epic runs in its own `{type}/{slug}` branch (`feature/`, `fix/`, `docs/`, `refactor/`, `chore/`), merged into `main` only after an `ACCEPTED` epic acceptance and the user's explicit merge choice — clean rollbacks and parallel epics.
- **Parallelism where the DAG allows**: independent tasks run concurrently; assigned gates run in parallel where the flow allows (Goal and Security in parallel, Code after them, QA after all assigned review gates).
- **Prompt linter**: the bundle builder verifies mandatory sections of every agent prompt (escalation protocol, gross violations, verdict formats) — a broken prompt fails the build.
- **Usage metrics and budgets**: per-stage token usage is logged in the state file and accumulated per epic into `.ai/metrics.md`; each full-profile epic gets a token budget (default 100M), the fast-track, analysis and design paths carry their own defaults in the pipeline skill — warn at 70%, stop-and-ask at 100%.
- **Multi-epic**: per-epic state files (`.ai/state/{epic}.md`) plus a queue; one active epic, switching only at stage boundaries, each epic on its own branch.
- **Analysis → development bridge**: the analyst saves a ready draft-brief (`.ai/briefs/{slug}-draft.md`) for findings that are ready — starting the conveyor after an analysis is a single step.

## Fast track (small changes)

Stage execution follows the flow assigned to each task — arbitrary skips are not allowed. Every task carries an assigned flow: Goal review on every task, Security review on risk triggers (crypto, user input, file paths, network, dependencies, auth), Code review and QA as assigned; the floor — implementer → goal review on every task → final epic acceptance — is never cut, and unassigned stages never run. Three named flow profiles:

| Profile | Path | When |
|---|---|---|
| full | the whole conveyor (default); each task follows its assigned flow | anything touching contracts, architecture, several modules |
| fast-track | Briefer → Developer → Code review (→ Security on risk triggers) → commit | small reversible edits: 1–2 files, no new contracts, no architectural decisions |
| analysis | the analysis track | expert judgment without code changes |

Fast-track guarantees that are never cut: a brief, the developer Phase 0, at least one full review, and a commit only after approval. The Briefer proposes the profile when a request meets the smallness criteria; the user always confirms. If the developer or reviewer smells architectural scale, they escalate and the task moves to the full conveyor with the brief already done.

## Analysis track

For requests that need expert judgment but no code changes: whole-project audits, feature feasibility, risk assessment. The track runs **parallel to the development conveyor** and never modifies code:

```
/analyze "audit the whole project"
        │
        ▼
Briefer (track: analysis; success criteria = questions the report must answer,
         focus: security | architecture | quality | all | feature feasibility)
        │
        ▼   parallel expert audits, by focus:
   architect ── security-review ── code-review ── tech-lead (feature feasibility)
        │
        ▼
analyst — synthesis: re-verifies expert claims against the actual code,
        resolves contradictions by evidence, prioritizes (severity × effort)
        │
        ▼
.ai/analysis/{epic}-{date}/REPORT.md + entry in the knowledge base (.ai/docs)
        │
        ▼
Bridge: "findings N and M are ready to become an epic — run the conveyor?"
```

- Every claim in the report is either verified against the code (`[verified]`) or honestly marked `[hypothesis]` with a way to check it.
- The report is registered in the project knowledge base, so the next development epic reads it through the wiki index.
- No QA / epic acceptance / review cycles in this track — it changes nothing; development starts only if you accept the bridge.

## Install

**From marketplace (primary):**
1. ZCode → Plugin Marketplace → **Add → Add Plugin Marketplace** → paste this repository's URL.
2. **Personal → ZCode Pipeline → Install** → restart the session.
3. Verify: 15 agents, `/init-project`, `pipeline` skill.

## Usage

```
/init-project                                  # once per project
"Run the pipeline: add password-phrase mode"   # any feature/fix/refactor
/analyze "audit the whole project"             # expert analysis, no code changes
/git-commit "fix: ..."                         # safe commit of staged changes
```

Then simply answer the interactive question rounds — everything else (stages, reviews, fixes, statuses, commits) is driven by the conveyor.

## Repository layout & contributing

```
marketplace.json            # marketplace catalog (repo root = marketplace)
zcode-pipeline/             # the plugin (dir name == manifest name)
  .zcode-plugin/plugin.json
  agents/                   # 15 subagents
  commands/init-project.md
  skills/pipeline/SKILL.md  # coordinator rules
  assets/AGENTS-template.md # global-rules template with personalization placeholders
scripts/validate_prompts.py  # prompt linter (self-contained from the repo)
zcode-pipeline-bundle.md    # generated artifact — do not edit by hand
```

Update cycle (commits and CHANGELOG in English):
1. Edit only `zcode-pipeline/{agents,commands,skills,assets}`.
2. Bump `version` in `zcode-pipeline/.zcode-plugin/plugin.json` **and** the plugin entry in `marketplace.json`.
3. `python3 scripts/validate_prompts.py` (it fails on missing mandatory sections or personal-data leaks — do not bypass).
   Automatic enforcement: **GitHub Actions CI** runs the linter on every push/PR; a **pre-commit hook** (`scripts/hooks/pre-commit`) blocks broken commits locally — install once with `git config core.hooksPath scripts/hooks`.
4. Commit + CHANGELOG entry; tag milestones; `git push --follow-tags`.
5. Update the plugin in ZCode → Settings → Plugins.
6. Create a GitHub Release for the tag: `gh release create vX.Y.Z --title "vX.Y.Z — Title" --notes "Summary"` — a release without notes looks unfinished.

History: [CHANGELOG.md](CHANGELOG.md)

## License

Copyright © 2026 Mikhail Ilinsky.

This program is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version.

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the [GNU General Public License](LICENSE) for more details.
