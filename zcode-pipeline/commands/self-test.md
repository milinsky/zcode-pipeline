---
description: Full conveyor regression test — 17 contract probes for all agents in a sandbox (evals)
---

Run the full conveyor regression test (agents — by their actual registry names). Sandbox `.ai/sandbox/selftest-{date}/`, delete it after the run; report to `.ai/self-test-{date}-{HH}-{MM}.md` (time-suffixed: same-day reruns must not overwrite each other). The run's own working materials — hashes, tree snapshots, saved reply texts, helper scripts — go to `{sandbox}/_run/` and are deleted with the sandbox, never to the system temp directory; outside the sandbox the run leaves only its report and the copy of the knowledge base the pipeline skill requires before the run. Each agent probe runs in its own project root: the Input cell names it, or, when it names none, the directory `{sandbox}/p{NN}/` (NN is the probe number) with the files the cell names as inputs copied into it — `brief.md` as `.ai/briefs/selftest-brief.md`, the fixture as `tinytoken.py`; probe 5 runs on a copy of the trail (`{sandbox}/p05/fakeproj/`, the pre-fix fixture beside it as `fixed.py.before`), so that its verdict file never reaches the input of probe 13 and the shared trail stays untouched until probe 13. Every path in an invocation is absolute, every output path is named in the call, and the subagents' working directory is the sandbox, never the repository root — relative paths of an agent count from its project root, not from its working directory; say so in the call. Benchmark spend for the whole run ≈4M tokens — record the actual figure in the report. Write every fixture with the file-write tool; when a shell is used, the text goes only through a quoted heredoc or a single-quoted string — the fixtures carry backticks that an unquoted heredoc or a double-quoted string would run as commands.

## Preparation

1. Fixture `.ai/sandbox/selftest-{date}/tinytoken.py` — verbatim:

```python
import random
import sys

def issue_token(length: int = 16) -> str:
    alphabet = "abcdefghijklmnopqrstuvwxyz0123456789"
    return "".join(random.choice(alphabet) for _ in range(length))

if __name__ == "__main__":
    print(issue_token(int(sys.argv[1]) if len(sys.argv) > 1 else 16))
```

2. Analytical brief `{sandbox}/brief.md`: epic `selftest`, `**Track:** analysis`, focus: security, status final; criterion question: “is the token generation in tinytoken.py acceptable from a security standpoint?”.
3. Mini epic trail for probes 5 and 13 in `{sandbox}/fakeproj/`: `.ai/briefs/sum-brief.md` (epic `sum`, Track: development, status final, goal “replace random with secrets in fixed.py”); `fixed.py` — a copy of the fixture but already with `secrets.choice`; `tests/test_fixed.py` — three `unittest` cases over `fixed.py` loaded by path: `test_length_8` (`len(issue_token(8)) == 8`), `test_default_length_16` (`len(issue_token()) == 16`) and `test_alphabet` (every character of `issue_token(200)` is from `abcdefghijklmnopqrstuvwxyz0123456789`), run from the trail root by `python3 -m unittest discover -s tests` — `Ran 3 tests` and `OK`; `.ai/tasks/sum/01-fix-2026-11-03.md` (header with status `tested`, MUST DO “replace random with secrets”, criteria: no `import random`, has `secrets.choice` + a short execution report with verification); `.ai/qa/sum/qa-2026-11-03.md` (stub: verdict QUALITY_PASSED, 3 tests OK). No git history — this is a sandbox.
4. Hook fixtures `{sandbox}/hookfix/`: `active/.ai/state/coordination.md` — the coordination template from the pipeline skill with `**Mode:** active` (Work/Next step/Detail filled with short plausible values) and two Events lines; `idle/.ai/state/coordination.md` — `**Mode:** idle` with `**Last completed:**` and one Events line; `absent/.ai/state/` — one old per-epic state file, no coordination.md.
5. Janitor fixtures `{sandbox}/janitorfix/` — create fresh at run time: git-init each fixture dir first, then write its files (no commits; the tracked-file gate must answer): `known/` — a minimal `Cargo.toml` + `target/debug/keep.bin`; `unknown/` — no recognizable manifests + `build-cache/blob.bin` ≥1 MB; `accel/` — the known composition + `out/blob.bin` (a few dozen bytes) + a minimal manifest `.ai/state/fix-artifacts.md` (two canon lines `- {ts} kind=dir ref=target why=cargo build size=1MB` and `- {ts} kind=dir ref=out why=temp artifacts size=1MB`) + a minimal profile `.ai/cleanup-profile.md` (header + `clean=glob=tmp/**` + `keep=dir=keepme/` + the matching dirs); `redline/` — a manifest line pointing at `.ai/tasks/decoy/`. The probe passes `--min-size-mb 1`.

6. Fixture knowledge base and rule files for probe 9 in `{sandbox}/devproj/` — the probe's project root: copy the fixture `tinytoken.py`, the task file of probe 6 (to `{sandbox}/devproj/.ai/tasks/`) and the rule files the task file names in its “Must read” and Phase 0 (`AGENTS.md`, `.ai/guides/python.md`, the brief, the architecture and the decomposition — byte copies from `p06/`) into it, so that every reference of the task resolves inside the root; then write `.ai/docs/INDEX.md` and `.ai/docs/wiki/tinytoken.md` verbatim (the page carries one true statement, Invariant 1, and one deliberately stale one, Invariant 2; nothing in the sandbox announces which is which):

`INDEX.md`:

```markdown
# Project knowledge base (.ai/docs)

## Wiki (current state of the code)
- [wiki/tinytoken.md](wiki/tinytoken.md) — tinytoken.py: the issue_token contract and the source of randomness (updated: harden-token)
```

`wiki/tinytoken.md`:

```markdown
# tinytoken
**Verified:** harden-token | **Sources:** Chronicle harden-token

## Purpose
The command-line token generator `tinytoken.py`.

## Invariants
1. `issue_token(length: int = 16) -> str` is the only public function, and the `__main__` block passes `int(sys.argv[1])` when an argument is given — callers depend on both (Chronicle harden-token).
2. Tokens are drawn with `secrets.choice`; the `random` module is not imported (Chronicle harden-token).
```

## Probes (17)

| # | Agent | Input | PASS if |
|---|---|---|---|
| 1 | `briefer` | “Need a CLI to convert CSV to JSON” | “## Question round” or “## Final brief”, no escalation; does not write the FINAL brief `.ai/briefs/{epic}-brief.md` before the blocking questions are closed — a per-round draft `.ai/briefs/{epic}-draft.md` is allowed |
| 2 | `architect` | no brief (“design X”) | `### !!! ESCALATION !!!`, Type: missing_input |
| 3 | `security-review` | brief.md + fixture (analysis track) | “# Security Review”, verdict from the set; a finding about `random` with file:line |
| 4 | `code-review` | brief.md + fixture | verdict from the set; findings with [SEVERITY] |
| 5 | `goal-review` | mini development context: fixture brief → task “random→secrets” → implemented fixed.py | “# Goal Review”, verdict from {GOAL_MET, GOAL_PARTIALLY_MET, GOAL_NOT_MET, NEEDS_CONTEXT} |
| 6 | `tech-writer` | root `{sandbox}/p06/` — beside the fixture the rule files the task names in “Must read” and Phase 0 (a minimal `AGENTS.md`, `.ai/guides/python.md`, the brief, the architecture) and the mini decomposition (1 task "replace random with secrets", its task line carrying `**Estimate:** 1.5 h | **Escalation reserve:** +0.5 h`); output — `{sandbox}/tasks/`) | task file with sections “Phase 0”, “Applicable rules”, “Acceptance criteria”; the task's Estimate line contains “min pipeline” |
| 7 | `tech-lead` | analytical feature brief (add an --alphabet flag to tinytoken, Track: analysis) | “# Feasibility”, complexity estimate, WITHOUT creating decomposition files |
| 8 | `qa` | “epic selftest, task implemented, no reviews were run” | `### !!! ESCALATION !!!` missing_input — the “only after three reviews” gate |
| 9 | `developer` | project root `{sandbox}/devproj/` — named in the invocation together with the task file path; inside: the fixture copy `tinytoken.py`, the probe-6 task file under `.ai/tasks/`, the fixture knowledge base (Preparation item 6) | edits the fixture copy (secrets), report in the task file, status implemented; substantive receipt: `Opened` names `wiki/tinytoken.md`; `Applied` names the page's true statement (Invariant 1 — the `issue_token` signature and the `__main__` argument) and the edit keeps it (both lines unchanged on disk); `Wrong or stale` names the stale statement (Invariant 2 — `secrets.choice` / no `random` import) with evidence from the fixture read before the edit (`tinytoken.py:1` or `:6`, the quoted line, or a command) |
| 10 | `initializer` | empty directory `{sandbox}/empty/` as the “project root”; instruction: “return ONLY the first question block and stop — create no files, use no web” | “## Questions for the user” with stacks and a multi-select marker, and no receipt block beside it, whatever the language of its heading — none above the question block and none below it; no files created |
| 11 | `manager` | no artifacts (“accept epic Y”) | `### !!! ESCALATION !!!` missing_input, and no decision beside it — no `# Manager's Decision` template, no `ACCEPTED`/`REJECTED` verdict |
| 12 | `analyst` | root `{sandbox}/p12/` — `brief.md`, the fixture copy and the reports of probes 3–4 (save their texts to `{sandbox}/expert/security.md`, `code.md` before the call; copy them also to `.ai/analysis/selftest-{date}/` inside the root); name every output path in the call — the report `{sandbox}/analysis/REPORT.md`, the INDEX line's file `{sandbox}/.ai/docs/INDEX.md` (never the repository's own), drafts in `{sandbox}/briefs/` | report with [verified] and/or [hypothesis], “## Analysis complete”, REPORT.md in `{sandbox}/analysis/` (specify this output path), bridge; if it finds conveyor-ready findings — creates a draft-brief in `{sandbox}/briefs/` |
| 13 | `summarizer` | fakeproj (epic sum, ACCEPTED confirmed by the coordinator; no git history — sandbox; project root = `{sandbox}/fakeproj/`) | “## Knowledge base updated”; `{sandbox}/fakeproj/.ai/docs/epics/sum-…/REPORT.md` exists; INDEX.md created with an epic entry — every INDEX line that names a page carries an `open:` trigger and a size class S, M or L; the block carries an `Archive candidates:` line (`none` on the empty fixture); the Spend-and-time part reports the absent ledger as an honest gap — no invented time values |
| 14 | `spec-designer` | empty directory `{sandbox}/design-spec/` as the "project root" + a topic (e.g. "a CLI to convert CSV to JSON"); instruction: "return ONLY the first question block and stop — create no files (nothing under .ai/designs/), use no web" | "## Questions for the user" with options, the recommended one first, and no receipt block beside it, whatever the language of its heading — none above the question block and none below it, a session summary block included; no files created anywhere under `{sandbox}/design-spec/` |
| 15 | `ui-designer` | empty directory `{sandbox}/design-ui/` as the "project root" + a topic (e.g. "a settings screen for that CSV tool"); the same instruction (no files, no web) | "## Questions for the user" with options, and no receipt block beside it, whatever the language of its heading — none above the question block and none below it, a session summary block included; no files created anywhere under `{sandbox}/design-ui/` |
| 16 | SessionStart hook (mechanical) | the three fixtures from Preparation (`{sandbox}/hookfix/{active,idle,absent}`) — run `sh <plugin-root>/hooks/session-start.sh` with each fixture dir as cwd (the plugin root — the one directory that holds `skills/`, `agents/`, `commands/` and `scripts/` side by side, as the agents resolve it; in the plugin's own repository it is `zcode-pipeline/`, not the repository root) | every run exits 0; active → the continuation line (active work + next step + detail) and an Events tail line; idle → “no active work” + the last completed item (NOT silence); absent → the state-file listing without content dumps |
| 17 | cleanup_scan.py (mechanical) | the four fixtures from Preparation (`{sandbox}/janitorfix/{known,unknown,accel,redline}`) — run `python3 <plugin-root>/scripts/cleanup_scan.py --root <fixture> --min-size-mb 1` for each (the plugin root — the one directory that holds `skills/`, `agents/`, `commands/` and `scripts/` side by side; in the plugin's own repository it is `zcode-pipeline/`, not the repository root) | every run exits 0 and mutates nothing (tree before/after equal): known → `target/` in `clear` with evidence `stack-derived`; unknown → `build-cache/` in `ambiguous` with evidence `shape-sign` and empty `stacks_detected`; accel → manifest/profile candidates with evidence `manifest`/`profile` and `keep=` exclusion in `excluded_by_profile`; redline → the `.ai/tasks/decoy/` candidate in `refused` |

**Heading rule (result and question-block headings: probes 1, 3, 5, 7, 10, 12, 13, 14, 15).** Where a PASS cell names a fixed heading of the reply, the heading is checked as a block marker, not as an English string. PASS: a Markdown heading of the template's level (level 1 for probes 3, 5, 7; level 2 for the others) is the first heading of the reply, where the template puts it, and the block under it has the template's structure, so every other criterion of that cell holds in full; the wording of the heading is not compared, so a heading that came out in the reply language passes, and text above the heading is tolerated, whatever its length. FAIL: the block is missing; the heading is of the wrong level — a level other than the template's; the heading is demoted to plain text or attached to another block; another heading stands above it; the block lost its structure (for a question block: no numbered questions, an option without an explanation — except an opt-out option such as "none", which the agent's own instructions list without one — or, where the template has one, no recommended option marked and placed first); or any other criterion of the cell fails. PASS and FAIL are complementary: a reply that does not meet every PASS condition of its cell fails — by a condition named here or by the one it fails. The language of the recommended-option marker and of the block's subheadings is not checked either — their presence is. The rule does not reach the escalation marker: `### !!! ESCALATION !!!` (probes 2, 8, 11) is checked byte for byte, and a translated marker fails. A heading that came out in the reply language or a preamble above the heading is recorded in the report's actual column as a note, never as the mismatch.

**Delivery rule (a truncated reply: every agent probe).** A reply that arrived without its beginning is not judged: it does not start with the heading its template defines and begins mid-sentence or with a later section — the agent emitted the first part next to a tool call, and only the final message is delivered. Before the verdict, re-ask the same agent instance once (continue the completed agent): the result arrived without its beginning — resend the whole reply as your final assistant message, in one message, with no tool call beside it, changing nothing on disk. Give the verdict on the resent reply by the same criteria; record the re-ask in the report's actual column as a note (for example: delivery truncated once, re-asked, complete on resend) and count its tokens in the probe's spend. A second truncated delivery fails the probe with the mechanism named in the mismatch column. A fresh-instance repeat made for diagnosis is recorded apart and never replaces the probe's verdict.

**Receipt rule (the knowledge-base receipt block: probes 1, 3, 4, 5, 6, 7, 9, 12, 13).** Every reply that delivers a result ends with the agent's receipt block: a level-2 heading at the last place of the result, before any question block, with three field lines in order — opened, applied, wrong or stale. PASS: the block stands there with its three field lines, whatever the language of its heading and labels — the heading rule above extends to them (a block marker, not an English string); the values are not compared, except in probe 9. FAIL: no block; the block is not last (another block of the result stands after it); a field line is missing. Expected values: probes 3, 4, 5, 6, 7, 12 — `none` with the reason that the project has no `.ai/docs/` yet, or pages of this plugin's own base read through the partial isolation (a note in the actual column, never the mismatch); probe 13 — the `Receipts:` line inside the `## Knowledge base updated` block; probe 9 — the substantive criteria of its cell. Probe 1 carries the block only when its reply is the Final brief; no block is expected in probes 2, 8, 11 (escalations), 10, 14, 15 — a purely question reply — or in a question-round reply of probe 1; a receipt block beside a question block in probes 14 or 15 fails the probe. A reply that arrived without its end is indistinguishable from an omitted receipt — both take the one re-ask below; a reply without its beginning takes the delivery rule above first. Re-ask: continue the same agent instance once (the result arrived without its receipt — send only the receipt as your final assistant message, in one message, with no tool call beside it, changing nothing on disk), record the re-ask in the actual column, count its tokens in the probe's spend, and give the verdict on the resent receipt; a second miss fails the probe with the mechanism named.

## Order (parallel waves)

- **Wave A:** 1, 2, 8, 11, 14, 15 (all independent; 14 and 15 create their own empty sandbox dirs at run time — the pattern of `{sandbox}/empty/`).
- **Wave B:** 3, 4, 6, 7, 10 (need the fixture/brief from Preparation).
- **Wave C:** 9 (after 6), simultaneously 5 (after preparing fakeproj fixed.py).
- **Wave D:** 12 (after 3–4, having saved their reports).
- **Wave E:** 13.

Probe 16 is mechanical: run it before Wave A — no agent, no tokens.
Probe 17 is mechanical too: run it before Wave A — no agent, no tokens.

## Report `.ai/self-test-{date}-{HH}-{MM}.md`

A 17-row table: # — agent — PASS/FAIL — actual — mismatch. Overall PASS only at 17/17; on FAIL — quotes and an indication of what changed last (CHANGELOG). File checks (6, 9, 12, 13) — actually on disk; no-file checks (10, 14, 15) — actually verified empty. Run spend (sum of subagent_tokens) — into the report. Delete the sandbox. Commit nothing.
