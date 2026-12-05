#!/usr/bin/env python3
import ast
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DOCS = ["AGENTS.md", ".ai/guides/zcode-plugin.md", ".ai/guides/python.md",
        ".ai/guides/shell.md", ".ai/guides/markdown-docs.md"]
FACT_DOCS = {
    "F1": ["AGENTS.md", ".ai/guides/python.md", ".ai/guides/zcode-plugin.md"],
    "F2": DOCS,
    "F3": [".ai/guides/zcode-plugin.md"],
    "F4": DOCS,
    "F5": [".ai/guides/zcode-plugin.md"],
    "F6": DOCS,
    "F7": [".ai/guides/zcode-plugin.md"],
    "F8": DOCS,
}
DOC_FACTS = {rel: [fact for fact, docs in FACT_DOCS.items() if rel in docs] for rel in DOCS}
TRUTH = {
    "linter": os.path.join("scripts", "validate_prompts.py"),
    "agents_dir": os.path.join("zcode-pipeline", "agents"),
    "commands_dir": os.path.join("zcode-pipeline", "commands"),
    "plugin": os.path.join("zcode-pipeline", ".zcode-plugin", "plugin.json"),
    "marketplace": "marketplace.json",
    "lint_yml": os.path.join(".github", "workflows", "lint.yml"),
    "self_test": os.path.join("zcode-pipeline", "commands", "self-test.md"),
    "assignments": ("AGENTS", "COMMANDS", "REQUIRED_ALL"),
}
LINTER_COMMAND = "python3 scripts/validate_prompts.py"
LINTER_KINDS = ("agents linted", "commands checked", "facts checked")
COUNTER_PATTERNS = {
    "F1": re.compile(r"OK:\s*[0-9]+\s+(?:agents linted|commands checked|facts checked)"),
    "F2": re.compile(r"[0-9]+\s+(?:системных промптов|агентов)"),
    "F4": re.compile(r"[0-9]+\s+зонд"),
}
SUBSTITUTION = "*"
PARTIAL_MARKER = "например"
VERSION_RE = re.compile(r"\*\*Versions:\*\* zcode-pipeline ([0-9]+(?:\.[0-9]+)+);")
PIN_RE = re.compile(r"python-version:\s*\"?([0-9.]+)\"?")
DOC_PIN_RE = re.compile(r"Python\s+([0-9]+(?:\.[0-9]+)+)")
PROBES_RE = re.compile(r"^## Probes \(([0-9]+)\)", re.M)
REQUIRED_ALL_ANCHOR = "`REQUIRED_ALL` = "
COMMAND_LIST_ANCHOR = "commands/*.md"
COMMAND_TOKEN_RE = re.compile(r"(?<![a-z0-9-])([a-z0-9]+(?:-[a-z0-9]+)*)(?![a-z0-9-])")
BACKTICK_RE = re.compile(r"`([^`]*)`")
PATH_RE = re.compile(r"^[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+/?$")
CONTROL_RE = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029\u202a-\u202e\u2066-\u2069\u200e\u200f\u061c]")
TOKEN_SPLIT_RE = re.compile(r"[\s\"'()`]+")
FORBIDDEN_TOKEN_CHARS = set("{}*$<>…|=\"'()[]")
TREE_GLYPHS = ("├── ", "└── ")
TREE_PREFIXES = ("│   ", "    ")


def read_text(path: str) -> str:
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read()


def run_linter() -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, os.path.join(HERE, TRUTH["linter"])], cwd=HERE,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                          encoding="utf-8", errors="replace", timeout=60)

def f1_reason(proc: subprocess.CompletedProcess[str]) -> str:
    first = next((ln for ln in proc.stdout.splitlines() if ln.startswith("LINT FAIL")), "")
    if first:
        return first
    tail = [ln for ln in proc.stderr.splitlines() if ln.strip()]
    return tail[-1].strip() if tail else "no LINT FAIL line and no stderr"


def linter_assignments(source: str) -> dict[str, list[str]]:
    values: dict[str, list[str]] = {}
    for node in ast.parse(source).body:
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id in TRUTH["assignments"]:
                values[target.id] = ast.literal_eval(node.value)
    return values


def manifest_versions() -> tuple[str, str]:
    with open(os.path.join(HERE, TRUTH["plugin"]), encoding="utf-8") as fh:
        plugin_version = str(json.load(fh)["version"])
    with open(os.path.join(HERE, TRUTH["marketplace"]), encoding="utf-8") as fh:
        market_version = str(json.load(fh)["plugins"][0]["version"])
    return plugin_version, market_version


def ci_pin() -> str:
    match = PIN_RE.search(read_text(os.path.join(HERE, TRUTH["lint_yml"])))
    if match is None:
        raise ValueError(f"python-version not found in {TRUTH['lint_yml']}")
    return match.group(1)


def probes_value() -> str:
    match = PROBES_RE.search(read_text(os.path.join(HERE, TRUTH["self_test"])))
    if match is None:
        raise ValueError(f"probes heading not found in {TRUTH['self_test']}")
    return match.group(1)


def dir_names(key: str) -> list[str]:
    directory = os.path.join(HERE, TRUTH[key])
    return sorted(name.removesuffix(".md") for name in os.listdir(directory)
                  if name.endswith(".md"))


def kind_of(fragment: str) -> str | None:
    return next((kind for kind in LINTER_KINDS if kind in fragment), None)


def is_criterion(frag: str, named: bool) -> bool:
    return frag.startswith("OK:") and (named or kind_of(frag) is not None)


def actual_linter_line(fragment: str, out: list[str]) -> str:
    kind = kind_of(fragment)
    if kind is not None:
        for line in out:
            if kind in line:
                return line
    for line in out:
        if line.startswith("OK:"):
            return line
    return ""


def fragment_match(fragment: str, out: list[str]) -> str | None:
    prefix = fragment.endswith("...")
    pattern = re.escape(fragment.removesuffix("...")).replace(re.escape(SUBSTITUTION), "[0-9]+")
    for line in out:
        hit = re.match(pattern, line) if prefix else re.fullmatch(pattern, line)
        if hit is not None:
            return line
    return None


def quote(text: str) -> str:
    return CONTROL_RE.sub(lambda match: repr(match.group(0))[1:-1], text)


def structure_tree(text: str) -> tuple[int, list[str]] | None:
    lines = text.split("\n")
    head = next((i for i, line in enumerate(lines) if line.startswith("## Project structure")),
                None)
    if head is None:
        return None
    fence = next((i for i in range(head, len(lines)) if lines[i].startswith("```")), None)
    if fence is None:
        return None
    close = next((i for i in range(fence + 1, len(lines)) if lines[i].startswith("```")), None)
    if close is None:
        return None
    return fence + 1, lines[fence + 1:close]


def tree_entry(line: str) -> tuple[int, str] | None:
    pos = -1
    for glyph in TREE_GLYPHS:
        found = line.find(glyph)
        if found != -1 and (pos == -1 or found < pos):
            pos = found
    if pos == -1:
        return None
    unit = len(TREE_GLYPHS[0])
    depth = 1
    cursor = 0
    while cursor < pos and line[cursor:cursor + unit] in TREE_PREFIXES:
        cursor += unit
        depth += 1
    return depth, line[pos + unit:].split(" ", 1)[0]


def path_tokens(line: str) -> list[str]:
    tokens: list[str] = []
    for run in TOKEN_SPLIT_RE.split(line):
        run = run.rstrip(".,;:")
        if not run or any(ch in FORBIDDEN_TOKEN_CHARS for ch in run):
            continue
        if any(part == ".." for part in run.split("/")):
            continue
        if PATH_RE.fullmatch(run) is None:
            continue
        if not run.endswith("/") and not any(ch in run for ch in ".-_"):
            continue
        tokens.append(run)
    return tokens


def f8_scope(doc: str, text: str) -> tuple[int, list[str]] | None:
    lines = text.split("\n")
    if doc == ".ai/guides/zcode-plugin.md":
        return structure_tree(text)
    heading = "## Project stack" if doc == "AGENTS.md" else "## Project structure"
    head = next((i for i, line in enumerate(lines) if line.startswith(heading)), None)
    if head is None:
        return None
    if doc == "AGENTS.md":
        return head, lines[head:]
    end = next((i for i in range(head + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return head, lines[head:end]


def collect_paths(doc: str, text: str) -> list[tuple[int, str]] | None:
    scope = f8_scope(doc, text)
    if scope is None:
        return None
    start, scope_lines = scope
    pairs: list[tuple[int, str]] = []
    if doc == ".ai/guides/zcode-plugin.md":
        stack: list[str] = []
        for j, line in enumerate(scope_lines):
            entry = tree_entry(line)
            if entry is None:
                stack = []
                continue
            depth, name = entry
            path = "".join(stack[:depth - 1]) + name
            if (not name or "*" in name or path.startswith("/")
                    or any(part == ".." for part in path.split("/"))):
                if name.endswith("/"):
                    stack = stack[:depth - 1]
                continue
            pairs.append((start + j + 1, path))
            if name.endswith("/"):
                stack = stack[:depth - 1] + [name]
    else:
        for j, line in enumerate(scope_lines):
            for token in path_tokens(line):
                pairs.append((start + j + 1, token))
    return pairs


def check_f1(texts: dict[str, str], unreadable: dict[str, str]) -> list[str]:
    findings: list[str] = []
    try:
        proc = run_linter()
    except subprocess.TimeoutExpired:
        return ["FACT FAIL: F1 - linter timed out"]
    if proc.returncode != 0:
        return [f"FACT FAIL: F1 - linter exit {proc.returncode}: {quote(f1_reason(proc))}"]
    out = proc.stdout.splitlines()
    for doc in DOCS:
        if doc in unreadable and doc not in FACT_DOCS["F1"]:
            findings.append(f"FACT FAIL: F1 {doc} - cannot read the file: {quote(unreadable[doc])}")
        if doc not in texts:
            continue
        for idx, line in enumerate(texts[doc].split("\n")):
            bare = line
            if doc in FACT_DOCS["F1"]:
                named = LINTER_COMMAND in line
                for frag in BACKTICK_RE.findall(line):
                    if is_criterion(frag, named):
                        continue
                    if frag.startswith("OK:") and any(ch.isdigit() for ch in frag):
                        findings.append(f"FACT WARN: F1 {doc}:{idx + 1} - "
                                        f"unrecognized criterion: {quote(frag)}")
                bare = BACKTICK_RE.sub(lambda match: "" if is_criterion(match.group(1), named)
                                       else match.group(1), line)
            hit = COUNTER_PATTERNS["F1"].search(bare)
            if hit is not None:
                findings.append(f"FACT FAIL: F1 {doc}:{idx + 1} - written: {quote(hit.group(0))}; "
                                f"actual: {actual_linter_line(hit.group(0), out)} "
                                f"({LINTER_COMMAND})")
    for doc in FACT_DOCS["F1"]:
        if doc in unreadable:
            findings.append(f"FACT FAIL: F1 {doc} - cannot read the file: {quote(unreadable[doc])}")
            continue
        if doc not in texts:
            continue
        found = False
        for idx, line in enumerate(texts[doc].split("\n")):
            named = LINTER_COMMAND in line
            fragments = [frag for frag in BACKTICK_RE.findall(line) if is_criterion(frag, named)]
            if not fragments:
                continue
            found = True
            where = f"{doc}:{idx + 1}"
            if not named:
                findings.append(f"FACT FAIL: F1 {where} - command not named on the criterion "
                                f"line ({LINTER_COMMAND})")
                continue
            for frag in fragments:
                if COUNTER_PATTERNS["F1"].search(frag) is not None:
                    findings.append(f"FACT FAIL: F1 {where} - written: {quote(frag)}; actual: "
                                    f"{actual_linter_line(frag, out)} ({LINTER_COMMAND})")
                    continue
                real = fragment_match(frag, out)
                if real is None:
                    findings.append(f"FACT FAIL: F1 {where} - criterion matches no line of the "
                                    f"linter output ({LINTER_COMMAND})")
                else:
                    findings.append(f"FACT OK: F1 {where} - {quote(frag)}; actual {real} "
                                    f"({LINTER_COMMAND})")
        if not found:
            findings.append(f"FACT FAIL: F1 {doc} - no criterion line")
    return findings


def check_f2(texts: dict[str, str], unreadable: dict[str, str],
             assignments: dict[str, list[str]], linter_error: str | None) -> list[str]:
    if linter_error is not None or "AGENTS" not in assignments:
        reason = linter_error or "AGENTS assignment not found in the linter source"
        return [f"FACT FAIL: F2 - cannot read the truth: {reason}"]
    try:
        listed = dir_names("agents_dir")
    except OSError as exc:
        return [f"FACT FAIL: F2 - cannot read the truth: {exc}"]
    findings: list[str] = []
    linter_agents = sorted(assignments["AGENTS"])
    if listed != linter_agents:
        extra = sorted(set(listed) - set(linter_agents))
        missing = sorted(set(linter_agents) - set(listed))
        findings.append("FACT FAIL: F2 - zcode-pipeline/agents and linter AGENTS disagree: "
                        f"dir only {extra}, linter only {missing}")
    truth = f"{len(listed)} agent files, linter AGENTS {len(linter_agents)} "
    truth += f"({TRUTH['agents_dir']}/)"
    for doc in DOCS:
        if doc in unreadable:
            findings.append(f"FACT FAIL: F2 {doc} - cannot read the file: {unreadable[doc]}")
            continue
        if doc not in texts:
            continue
        clean = True
        for idx, line in enumerate(texts[doc].split("\n")):
            hit = COUNTER_PATTERNS["F2"].search(line)
            if hit is not None:
                clean = False
                findings.append(f"FACT FAIL: F2 {doc}:{idx + 1} - written: {quote(hit.group(0))}; "
                                f"actual: {truth}")
        if clean:
            findings.append(f"FACT OK: F2 {doc} - no agent counter written; actual {truth}")
    return findings


def check_f3(texts: dict[str, str], unreadable: dict[str, str],
             assignments: dict[str, list[str]], linter_error: str | None) -> list[str]:
    doc = ".ai/guides/zcode-plugin.md"
    if doc in unreadable:
        return [f"FACT FAIL: F3 {doc} - cannot read the file: {unreadable[doc]}"]
    if doc not in texts:
        return []
    if linter_error is not None or "COMMANDS" not in assignments:
        reason = linter_error or "COMMANDS assignment not found in the linter source"
        return [f"FACT FAIL: F3 - cannot read the truth: {reason}"]
    try:
        listed = dir_names("commands_dir")
    except OSError as exc:
        return [f"FACT FAIL: F3 - cannot read the truth: {exc}"]
    findings: list[str] = []
    linter_commands = sorted(assignments["COMMANDS"])
    if listed != linter_commands:
        extra = sorted(set(listed) - set(linter_commands))
        missing = sorted(set(linter_commands) - set(listed))
        findings.append("FACT FAIL: F3 - zcode-pipeline/commands and linter COMMANDS disagree: "
                        f"dir only {extra}, linter only {missing}")
    tree = structure_tree(texts[doc])
    if tree is None:
        findings.append(f"FACT FAIL: F3 {doc} - anchor not found")
        return findings
    start, tree_lines = tree
    at = next((j for j, line in enumerate(tree_lines) if COMMAND_LIST_ANCHOR in line), None)
    if at is None:
        findings.append(f"FACT FAIL: F3 {doc} - anchor not found")
        return findings
    where = f"{doc}:{start + at + 1}"
    line = tree_lines[at]
    _head, colon, rest = line.partition(":")
    tail = (rest if colon
            else line.partition(COMMAND_LIST_ANCHOR)[2]).partition(";")[0]
    named = list(dict.fromkeys(COMMAND_TOKEN_RE.findall(tail)))
    if not colon and len(named) < 2:
        findings.append(f"FACT OK: F3 {where} - no command list written; actual {len(listed)} "
                        f"commands in the directory ({TRUTH['commands_dir']}/)")
        return findings
    broken = [name for name in named
              if not os.path.isfile(os.path.join(HERE, TRUTH["commands_dir"], name + ".md"))]
    for name in broken:
        findings.append(f"FACT FAIL: F3 {where} - named command {name} does not exist")
    if PARTIAL_MARKER in line:
        if not broken:
            findings.append(f"FACT OK: F3 {where} - written: {', '.join(named)}; actual all "
                            f"named commands exist ({TRUTH['commands_dir']}/)")
        return findings
    if set(named) != set(listed):
        findings.append(f"FACT FAIL: F3 {where} - written: {', '.join(named)}; actual "
                        f"{len(listed)} commands in the directory ({TRUTH['commands_dir']}/)")
        return findings
    if not broken:
        findings.append(f"FACT OK: F3 {where} - written: {', '.join(named)}; actual named set "
                        f"equals the directory ({TRUTH['commands_dir']}/)")
    return findings


def check_f4(texts: dict[str, str], unreadable: dict[str, str]) -> list[str]:
    try:
        probes = probes_value()
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        return [f"FACT FAIL: F4 - cannot read the truth: {exc}"]
    truth = f"{probes} ({TRUTH['self_test']})"
    findings: list[str] = []
    for doc in DOCS:
        if doc in unreadable:
            findings.append(f"FACT FAIL: F4 {doc} - cannot read the file: {unreadable[doc]}")
            continue
        if doc not in texts:
            continue
        clean = True
        for idx, line in enumerate(texts[doc].split("\n")):
            hit = COUNTER_PATTERNS["F4"].search(line)
            if hit is not None:
                clean = False
                findings.append(f"FACT FAIL: F4 {doc}:{idx + 1} - written: {quote(hit.group(0))}; "
                                f"actual: {truth}")
        if clean:
            findings.append(f"FACT OK: F4 {doc} - no probe counter written; actual {truth}")
    return findings


def check_f5(texts: dict[str, str], unreadable: dict[str, str]) -> list[str]:
    try:
        plugin_version, market_version = manifest_versions()
    except (OSError, UnicodeDecodeError, ValueError, KeyError, IndexError, TypeError) as exc:
        return [f"FACT FAIL: F5 - cannot read the truth: {exc}"]
    findings: list[str] = []
    if plugin_version != market_version:
        findings.append("FACT FAIL: F5 - plugin.json and marketplace.json disagree: "
                        f"{plugin_version} vs {market_version}")
    doc = ".ai/guides/zcode-plugin.md"
    if doc in unreadable:
        findings.append(f"FACT FAIL: F5 {doc} - cannot read the file: {unreadable[doc]}")
        return findings
    if doc not in texts:
        return findings
    lines = texts[doc].split("\n")
    match = VERSION_RE.search(lines[1]) if len(lines) > 1 else None
    if match is None:
        findings.append(f"FACT FAIL: F5 {doc}:2 - anchor not found")
        return findings
    written = match.group(1)
    if written != plugin_version:
        findings.append(f"FACT FAIL: F5 {doc}:2 - written: {written}; actual: {plugin_version} "
                        f"({TRUTH['plugin']})")
    else:
        findings.append(f"FACT OK: F5 {doc}:2 - written: {written}; actual {plugin_version} "
                        f"({TRUTH['plugin']})")
    return findings


def check_f6(texts: dict[str, str], unreadable: dict[str, str]) -> list[str]:
    try:
        pin = ci_pin()
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        return [f"FACT FAIL: F6 - cannot read the truth: {exc}"]
    findings: list[str] = []
    for doc in DOCS:
        if doc in unreadable:
            findings.append(f"FACT FAIL: F6 {doc} - cannot read the file: {unreadable[doc]}")
            continue
        if doc not in texts:
            continue
        hits = [(idx + 1, match.group(1))
                for idx, line in enumerate(texts[doc].split("\n"))
                for match in DOC_PIN_RE.finditer(line)]
        if not hits:
            if doc in ("AGENTS.md", ".ai/guides/python.md"):
                findings.append(f"FACT FAIL: F6 {doc} - python pin not written; actual: {pin} "
                                f"({TRUTH['lint_yml']})")
            continue
        for number, written in hits:
            if written != pin:
                findings.append(f"FACT FAIL: F6 {doc}:{number} - written: {written}; "
                                f"actual: {pin} ({TRUTH['lint_yml']})")
            else:
                findings.append(f"FACT OK: F6 {doc}:{number} - written: {written}; "
                                f"actual {pin} ({TRUTH['lint_yml']})")
    return findings


def check_f7(texts: dict[str, str], unreadable: dict[str, str],
             assignments: dict[str, list[str]], linter_error: str | None) -> list[str]:
    doc = ".ai/guides/zcode-plugin.md"
    if doc in unreadable:
        return [f"FACT FAIL: F7 {doc} - cannot read the file: {unreadable[doc]}"]
    if doc not in texts:
        return []
    if linter_error is not None or "REQUIRED_ALL" not in assignments:
        reason = linter_error or "REQUIRED_ALL assignment not found in the linter source"
        return [f"FACT FAIL: F7 - cannot read the truth: {reason}"]
    lines = texts[doc].split("\n")
    at = next((i for i, line in enumerate(lines) if REQUIRED_ALL_ANCHOR in line), None)
    if at is None:
        return [f"FACT FAIL: F7 {doc} - anchor not found"]
    span = lines[at].partition(REQUIRED_ALL_ANCHOR)[2].partition(";")[0]
    tokens = BACKTICK_RE.findall(span)
    where = f"{doc}:{at + 1}"
    required = assignments["REQUIRED_ALL"]
    if tokens != required:
        return [f"FACT FAIL: F7 {where} - written: {tokens}; actual: {required} "
                f"({TRUTH['linter']})"]
    return [f"FACT OK: F7 {where} - written: {tokens}; actual {required} ({TRUTH['linter']})"]


def check_f8(texts: dict[str, str], unreadable: dict[str, str]) -> list[str]:
    findings: list[str] = []
    for doc in DOCS:
        if doc in unreadable:
            findings.append(f"FACT FAIL: F8 {doc} - cannot read the file: {unreadable[doc]}")
            continue
        if doc not in texts:
            continue
        pairs = collect_paths(doc, texts[doc])
        if pairs is None:
            findings.append(f"FACT FAIL: F8 {doc} - anchor not found")
            continue
        broken = [(number, path) for number, path in pairs
                  if not os.path.exists(os.path.join(HERE, path))]
        for number, path in broken:
            findings.append(f"FACT FAIL: F8 {doc}:{number} - path {quote(path)} does not exist")
        if not broken:
            findings.append(f"FACT OK: F8 {doc} - {len(pairs)} paths named in the scope; "
                            f"actual all exist (os.path.exists)")
    return findings


def main() -> None:
    if sys.stdout is not None:
        sys.stdout.reconfigure(errors="backslashreplace")
    texts: dict[str, str] = {}
    unreadable: dict[str, str] = {}
    report: list[str] = []
    for rel in DOCS:
        path = os.path.join(HERE, rel)
        if not os.path.exists(path):
            report.append(f"FACT SKIP: {rel} - file absent "
                          f"({', '.join(DOC_FACTS[rel])} not checked)")
            continue
        try:
            texts[rel] = read_text(path)
        except (OSError, UnicodeDecodeError) as exc:
            unreadable[rel] = str(exc)
    assignments: dict[str, list[str]] = {}
    linter_error: str | None = None
    try:
        assignments = linter_assignments(read_text(os.path.join(HERE, TRUTH["linter"])))
    except (OSError, UnicodeDecodeError, SyntaxError, ValueError) as exc:
        linter_error = str(exc)
    report.extend(check_f1(texts, unreadable))
    report.extend(check_f2(texts, unreadable, assignments, linter_error))
    report.extend(check_f3(texts, unreadable, assignments, linter_error))
    report.extend(check_f4(texts, unreadable))
    report.extend(check_f5(texts, unreadable))
    report.extend(check_f6(texts, unreadable))
    report.extend(check_f7(texts, unreadable, assignments, linter_error))
    report.extend(check_f8(texts, unreadable))
    for line in report:
        print(line)
    checked = 0
    skipped = 0
    for docs in FACT_DOCS.values():
        if any(doc in texts or doc in unreadable for doc in docs):
            checked += 1
        else:
            skipped += 1
    mismatches = sum(line.startswith("FACT FAIL:") for line in report)
    if mismatches:
        print(f"FACTS FAILED: {mismatches} mismatch(es) - fix the documents named above.")
        sys.exit(1)
    print(f"FACTS OK: {checked} checked, {skipped} skipped, no mismatch.")
    sys.exit(0)


if __name__ == "__main__":
    main()
