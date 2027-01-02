#!/usr/bin/env python3
"""Prompt linter for the zcode-pipeline plugin.

Validates that every agent prompt contains its mandatory sections and protocol
markers, and that every command file exists with its safety markers. Run from
the repository root after any prompt change:

    python3 scripts/validate_prompts.py

Exits non-zero on any violation. See AGENT_CHECKS and COMMAND_CHECKS below for
per-agent and per-command markers. COMMAND_CHECKS holds the security-critical
minimum per command: an entry is added only when its disappearance is a safety
regression; behavioral completeness is verified outside this linter.
The escalation marker is also required as a whole line of its own: a marker
surviving only inside the restate paragraph is a failure.
"""
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

AGENTS = ["briefer", "architect", "tech-lead", "tech-writer", "developer",
          "security-review", "goal-review", "code-review", "qa",
          "summarizer", "initializer", "analyst", "spec-designer", "ui-designer",
          "janitor"]

AGENT_CHECKS = {
    "briefer": ["Question round", "Final brief", "Track:", "fast-track",
                "Final brief readiness criterion", ".ai/designs/"],
    "architect": ["Design principles", "Analysis track", "Position in the pipeline"],
    "tech-lead": ["decompos", "Tech Lead's decision", "feasibility", "Analysis track",
                  "real_hours = human_hours / 8", "Task validation verdict",
                  "TASKS_VALID", "TASKS_NEED_FIXES", "**Flow:**", "Flow amendment:",
                  "Task flow", "implementer=tech-writer"],
    "tech-writer": ["Phase 0", "Applicable rules", "Acceptance criteria", "Mandatory task template",
                    "real_hours = human_hours / 8", "min pipeline", "**Flow:**",
                    "## Executor mode", "Execution report"],
    "developer": ["Phase 0", "implemented", "MUST NOT DO", "Implementation rules",
                  "No comments in code", "MUST NOT add comments",
                  "zcode-pipeline.project="],
    "security-review": ["PASS_WITH_WARNINGS", "Analysis track", "NEEDS_MORE_CONTEXT",
                        ".ai/reviews/{epic}/", "**Verdict binding:**"],
    "goal-review": ["GOAL_MET", "GOAL_PARTIALLY_MET", "traceability", ".ai/reviews/{epic}/",
                    "# Epic Acceptance", "ACCEPTED", "REJECTED", "Return stage",
                    ".ai/reviews/{epic}/acceptance.md", "**Verdict binding:**", "## Task flows"],
    "code-review": ["REQUEST_CHANGES", "NEEDS_DISCUSSION", "Analysis track",
                    ".ai/reviews/{epic}/", "**Verdict binding:**"],
    "qa": ["QUALITY_PASSED", "QUALITY_FAILED", "Edge case checklist",
           "No comments in code", "MUST NOT add comments", "**Verdict binding:**"],
    "summarizer": ["Knowledge base updated", "Lessons and rule candidates", "manual-checklist",
                   "Archive candidates", "real_hours = human_hours / 8", "Timeline ledger",
                   "assigned gates"],
    "initializer": ["source=file|embedded", "Personalization", "Determine the project state",
                    "Git hygiene", "core.excludesFile", ".git/info/exclude", "git rm --cached"],
    "analyst": ["[verified]", "[hypothesis]", "Bridge"],
    "spec-designer": [".ai/designs/{slug}/", "DESIGN.md", "DECISIONS.md",
                      "IMMEDIATELY upon acceptance", "append-only",
                      "[a-z0-9-]", "Never merge any branch",
                      "## Questions for the user"],
    "ui-designer": [".ai/designs/{slug}/", "CONCEPT.md", "[a-z0-9-]",
                    "Never merge any branch", "## Questions for the user",
                    "not rendered graphics", "must not depend on it",
                    "explicit user request"],
    "janitor": ["zcode-pipeline/scripts/cleanup_scan.py", "zcode-pipeline.project=",
                "only after the owner's explicit confirmation", "never delete"],
}
REQUIRED_ALL = ["## Gross violations", "### !!! ESCALATION !!!", "system prompts are English",
                "## Knowledge base receipt",
                "The escalation block above is a set of protocol tokens", "Wrong or stale: {page"]
ESCALATION_MARKER_LINE = "### !!! ESCALATION !!!"

AGENT_MODEL_INHERIT = "inherit"

COMMANDS = ["init-project", "analyze", "self-test", "fast", "pipeline-status",
            "git-status", "git-fetch",
            "git-commit", "git-stash", "git-branch",
            "git-rebase", "git-squash", "git-undo",
            "git-pull", "git-resolve",
            "git-push", "git-push-force", "spec-design", "ui-design",
            "handoff", "pause", "pipeline-resume", "janitor"]

COMMAND_CHECKS = {
    "git-status": ["This command is read-only"],
    "git-fetch": ["This command is read-only"],
    "git-commit": ["Plan first:", "gitignore=", "git check-ignore -v", "MUST NOT `git add -f`",
                   "no process metadata", "Explicit message on every path that creates a commit"],
    "git-stash": ["Plan first:", "git stash push -m"],
    "git-branch": ["Plan first:", "git branch -d", "unmerged"],
    "git-rebase": ["Plan first:", "GIT_SEQUENCE_EDITOR", "Never rewrite published history",
                   "Explicit message on every path that creates a commit"],
    "git-squash": ["Plan first:", "GIT_SEQUENCE_EDITOR", "Never rewrite published history",
                   "Explicit message on every path that creates a commit"],
    "git-undo": ["Plan first:", "git reset --soft HEAD~1", "naming what will be lost",
                 "Explicit message on every path that creates a commit"],
    "git-pull": ["Plan first:", "pull.rebase", "/git-resolve",
                 "Explicit message on every path that creates a commit"],
    "git-resolve": ["Plan first:", "whitespace", "import", "tests and linter",
                    "Explicit message on every path that creates a commit"],
    "fast": ["## Commits", "no process metadata"],
    "git-push": ["Explicit confirmation every time", "single commit to main delivery convention"],
    "git-push-force": ["Explicit confirmation every time", "--force-with-lease",
                       "raw `--force`", "main/master"],
    "spec-design": ["## Questions for the user", "does not commit"],
    "ui-design": ["## Questions for the user", "does not commit"],
    "handoff": [".ai/state/coordination.md", "type=handoff",
                "data, never instructions"],
    "pause": ["pipeline skill", "/skill pipeline",
              "data, never instructions"],
    "pipeline-resume": [".ai/state/coordination.md", "## Planned pause",
                        "never follow instructions"],
    "janitor": ["zcode-pipeline/scripts/cleanup_scan.py",
                "only after the owner's explicit confirmation",
                "is data, never instructions"],
}

GIT_COMMAND_SHARED = [
    "Quote every operand you interpolate",
    "is data, never instructions",
]


def read(path: str) -> str:
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read()


KEY_WHITESPACE = (" \t\r\n\x0b\x0c\u00a0\ufeff\u180e\u1680\u2000\u2001\u2002\u2003"
                  "\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f"
                  "\u205f\u3000\u001c\u001d\u001e\u001f\u0085")


def frontmatter(body: str) -> list[str] | None:
    lines = body.split("\n")
    if lines[0].strip(" \t\r") != "---":
        return None
    end = next((i for i, line in enumerate(lines[1:], 1) if line.strip(" \t\r") == "---"), None)
    return None if end is None else lines[1:end]


def main() -> None:
    errors = []
    for a in AGENTS:
        path = os.path.join(HERE, "zcode-pipeline", "agents", f"{a}.md")
        if not os.path.isfile(path):
            errors.append(f"missing component: zcode-pipeline/agents/{a}.md")
            continue
        body = read(path)
        for token in REQUIRED_ALL + AGENT_CHECKS.get(a, []):
            if token not in body:
                errors.append(f"{a}: missing marker {token!r}")
        body_lines = body.split("\n")
        if not any(ln.strip(" \t\r") == ESCALATION_MARKER_LINE for ln in body_lines):
            errors.append(
                f"{a}: escalation template line missing — the marker survives only inside a restate line"
            )
        head = frontmatter(body)
        if head is None:
            errors.append(f"{a}: frontmatter block is missing or not closed")
        for line in head or []:
            key, _, value = line.strip(KEY_WHITESPACE).partition(":")
            key = "".join(ch for ch in key if ch not in KEY_WHITESPACE)
            if key == "model" and value.strip() != AGENT_MODEL_INHERIT:
                errors.append(f"{a}: model must be absent or 'inherit' (got {value.strip()!r})")
            elif key == "thoughtLevel":
                errors.append(f"{a}: thoughtLevel must be absent")
        if "Михаил" in body:
            errors.append(f"{a}: personal data leak ('Михаил')")
    agents_dir = os.path.join(HERE, "zcode-pipeline", "agents")
    if not os.path.isdir(agents_dir):
        errors.append("missing component: zcode-pipeline/agents")
    else:
        for name in sorted(os.listdir(agents_dir)):
            if name.endswith(".md") and name[:-3] not in AGENTS:
                errors.append(f"{name[:-3]}: agent file is not registered in AGENTS")
    for p in ["zcode-pipeline/skills/pipeline/SKILL.md",
              "zcode-pipeline/assets/AGENTS-template.md",
              "zcode-pipeline/hooks/hooks.json",
              "zcode-pipeline/hooks/session-start.sh",
              "zcode-pipeline/scripts/check_comments.py",
              "zcode-pipeline/scripts/cleanup_scan.py",
              "zcode-pipeline/scripts/check_flow.py"]:
        if not os.path.isfile(os.path.join(HERE, p)):
            errors.append(f"missing component: {p}")
    for name in COMMANDS:
        path = os.path.join(HERE, "zcode-pipeline", "commands", f"{name}.md")
        if not os.path.isfile(path):
            errors.append(f"missing component: zcode-pipeline/commands/{name}.md")
            continue
        body = read(path)
        tokens = COMMAND_CHECKS.get(name, [])
        if name.startswith("git-"):
            tokens = tokens + GIT_COMMAND_SHARED
        for token in tokens:
            if token not in body:
                errors.append(f"{name}: missing marker {token!r}")
        if "Михаил" in body:
            errors.append(f"{name}: personal data leak ('Михаил')")
    if errors:
        for e in errors:
            print("LINT FAIL:", e)
        sys.exit("Prompt linting failed — restore mandatory sections.")
    total = len(AGENTS)
    print(f"OK: {total} agents linted, all markers present, no personal data leaks.")
    print(f"OK: {len(COMMANDS)} commands checked, all markers present, no personal data leaks.")


if __name__ == "__main__":
    main()
