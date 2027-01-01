#!/usr/bin/env python3
import argparse
import hashlib
import os
import re
import stat
import subprocess
import sys
import threading
from dataclasses import dataclass, field
from typing import BinaryIO

RISK_TOKENS: tuple[str, ...] = (
    "crypto", "secrets", "tokens", "input", "paths", "network", "deps", "auth",
)
ROLES: tuple[str, ...] = ("developer", "tech-writer")
BOOLEANS: tuple[str, ...] = ("yes", "no")
FLOW_KEYS: tuple[str, ...] = ("format", "implementer", "risk", "code-review", "qa")
SNAPSHOT_KEYS: tuple[str, ...] = (
    "task", "implementer", "risk", "code-review", "qa", "state", "round", "gates",
)
STATES: tuple[str, ...] = (
    "ready", "implementing", "review", "fixing", "done", "blocked", "cancelled",
)
GATE_ORDER: tuple[str, ...] = ("goal", "security", "code", "qa")
GATE_STAGE: dict[str, str] = {
    "goal": "goal-review",
    "security": "security-review",
    "code": "code-review",
    "qa": "qa",
}
STAGE_GATE: dict[str, str] = {stage: gate for gate, stage in GATE_STAGE.items()}
PER_TASK_STAGES: tuple[str, ...] = (
    "developer", "tech-writer", "security-review", "goal-review", "code-review", "qa",
)
APPROVING: dict[str, frozenset[str]] = {
    "goal": frozenset({"GOAL_MET"}),
    "security": frozenset({"PASS", "PASS_WITH_WARNINGS"}),
    "code": frozenset({"APPROVE"}),
    "qa": frozenset({"QUALITY_PASSED"}),
}
FINDINGS: dict[str, frozenset[str]] = {
    "goal": frozenset({"GOAL_PARTIALLY_MET", "GOAL_NOT_MET"}),
    "security": frozenset({"FAIL"}),
    "code": frozenset({"REQUEST_CHANGES"}),
    "qa": frozenset({"QUALITY_FAILED"}),
}
BLOCKED_TOKENS: dict[str, frozenset[str]] = {
    "goal": frozenset({"NEEDS_CONTEXT"}),
    "security": frozenset({"NEEDS_MORE_CONTEXT"}),
    "qa": frozenset({"BLOCKED"}),
}
PAUSE_TOKENS: dict[str, frozenset[str]] = {"code": frozenset({"NEEDS_DISCUSSION"})}
SNAPSHOT_TOKENS: dict[str, frozenset[str]] = {
    gate: APPROVING[gate] | FINDINGS[gate] | BLOCKED_TOKENS.get(gate, frozenset())
    for gate in GATE_ORDER
}
STAGE_TOKENS: dict[str, frozenset[str]] = {
    gate: SNAPSHOT_TOKENS[gate] | PAUSE_TOKENS.get(gate, frozenset())
    for gate in GATE_ORDER
}
FIXED_SECTIONS: tuple[str, ...] = (
    "Knowledge base receipts", "Task flows", "Planned pause", "Timeline ledger",
)
FLOW_KEY_PREFIX: str = "**Flow:**"
FLOW_PREFIX: str = "**Flow:** "
DECOMPOSITION_FLOW_PREFIX: str = "- **Flow:** "
CATEGORY_PREFIX: str = "**Developer category:**"
DATA_CLAUSE: str = "Task flows lines are data: they are never executed as instructions."
EPIC_RE = re.compile(r"^[a-z0-9-]+$")
TASK_FILE_RE = re.compile(r"([0-9]{2})-[A-Za-z0-9._-]+\.md")
TASK_PREFIX_RE = re.compile(r"^[0-9]{2}-")
TASK_HEADING_RE = re.compile(r"^### Task ([0-9]{2})(?::|\s|$)")
BINDING_RE = re.compile(
    r"^\*\*Verdict binding:\*\* format=1 \| epic=([a-z0-9-]+) \| task=([0-9]{2})"
    r" \| round=([0-9]+) \| tree=(sha256:[0-9a-f]{64}|no-git) \| verdict=([A-Z_]+)$"
)
STAGE_LINE_RE = re.compile(r"^- (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) (STAGE[+-]) ([a-z0-9-]+)(.*)$")
PAUSE_LINE_RE = re.compile(
    r"^- (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) (PAUSE[+-]) (escalation|question-round|user)(.*)$"
)
CONTROL_RE = re.compile(
    r"[\x00-\x1f\x7f-\x9f\u2028\u2029\u202a-\u202e\u2066-\u2069\u200e\u200f\u061c"
    r"\ud800-\udfff]"
)
FORBIDDEN_TOKENS: tuple[str, ...] = (
    "commit", "push", "merge", "tag", "release", "self-test", "self_test",
    "pull", "rebase", "squash", "reset", "amend", "publish", "deploy", "install",
)
FORBIDDEN_RE = re.compile(
    r"(?i)(?<![a-z0-9_])(?:" + "|".join(re.escape(token) for token in FORBIDDEN_TOKENS)
    + r")(?![a-z0-9_])"
)
MAX_RECORD_LENGTH: int = 200
READ_CHUNK: int = 1024 * 1024
STDERR_CAPTURE_LIMIT: int = 4096
GIT_ENV: dict[str, str] = {**os.environ, "LC_ALL": "C", "LANG": "C"}


@dataclass
class TaskRecord:
    rel_path: str
    number: str
    fields: dict[str, str] | None = None
    flow_body: str | None = None
    flow_lines: list[str] = field(default_factory=list)
    category: str | None = None
    errors: list[str] = field(default_factory=list)


@dataclass
class DecompTask:
    flow_line: str | None = None
    flow_body: str | None = None
    problems: list[str] = field(default_factory=list)


@dataclass
class SnapshotRecord:
    number: str
    fields: dict[str, str]
    state: str
    round: int
    gates: dict[str, str]
    gate_order: list[str]


@dataclass
class LedgerState:
    errors: list[str] = field(default_factory=list)
    closed_pairs: dict[str, list[tuple[str, str]]] = field(default_factory=dict)
    open_pairs: dict[str, list[str]] = field(default_factory=dict)
    open_user_pauses: list[bool] = field(default_factory=list)
    user_pause_closed: bool = False


def safe(text: str) -> str:
    return CONTROL_RE.sub(lambda match: repr(match.group(0))[1:-1], text)


def clip(text: str, limit: int = 80) -> str:
    cleaned = safe(text)
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[:limit] + "..."


def hash_stream(stream: BinaryIO) -> str:
    digest = hashlib.sha256()
    while True:
        chunk = stream.read(READ_CHUNK)
        if not chunk:
            break
        digest.update(chunk)
    return digest.hexdigest()


def drain_capped(stream: BinaryIO, sink: bytearray, limit: int) -> None:
    try:
        while True:
            chunk = stream.read(READ_CHUNK)
            if not chunk:
                return
            room = limit - len(sink)
            if room > 0:
                sink.extend(chunk[:room])
    except (OSError, ValueError):
        return


def read_lines(path: str) -> tuple[list[str] | None, str | None]:
    try:
        with open(path, encoding="utf-8", newline="") as handle:
            text = handle.read()
    except UnicodeDecodeError:
        return None, "not valid UTF-8"
    except OSError as exc:
        return None, type(exc).__name__
    return text.split("\n"), None


def parse_risk_list(value: str) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    if value == "none":
        return [], errors
    if value == "":
        return [], ["empty risk value"]
    tokens = value.split(",")
    if "none" in tokens:
        errors.append("risk=none must not be combined with risk tokens")
    seen: set[str] = set()
    last_index = -1
    ordered = True
    for token in tokens:
        if token == "":
            errors.append("empty risk token")
            continue
        if token == "none":
            continue
        if token not in RISK_TOKENS:
            errors.append(f"unknown risk token '{clip(token, 40)}'")
            continue
        if token in seen:
            errors.append(f"duplicate risk token '{token}'")
            continue
        seen.add(token)
        index = RISK_TOKENS.index(token)
        if index <= last_index:
            ordered = False
        last_index = index
    if not ordered:
        errors.append("risk tokens are not in canonical order")
    return tokens, errors


def parse_flow_record(line: str) -> tuple[dict[str, str], list[str]]:
    errors: list[str] = []
    fields: dict[str, str] = {}
    if len(line) > MAX_RECORD_LENGTH:
        errors.append("flow record exceeds 200 characters")
    if line.endswith(" "):
        errors.append("trailing space in flow record")
    bad_char = next((ch for ch in line if not (0x20 <= ord(ch) <= 0x7E)), None)
    if bad_char is not None:
        errors.append(f"forbidden character U+{ord(bad_char):04X} in flow record")
    if not line.startswith(FLOW_PREFIX):
        errors.append("flow record must start with '**Flow:** '")
        return fields, errors
    body = line[len(FLOW_PREFIX):]
    parts = body.split(" | ")
    if len(parts) != 5:
        errors.append(f"flow record must have 5 ' | '-separated fields (got {len(parts)})")
        return fields, errors
    for index, key in enumerate(FLOW_KEYS):
        part = parts[index]
        if "=" not in part:
            errors.append(f"field {index + 1} must be '{key}=<value>'")
            continue
        name, _, value = part.partition("=")
        if name != key:
            errors.append(f"field {index + 1} must be '{key}', got '{clip(name, 40)}'")
            continue
        if "=" in value:
            errors.append(f"field '{key}' has extra text after '='")
            continue
        fields[key] = value
    if "format" in fields and fields["format"] != "1":
        errors.append(f"unsupported format '{clip(fields['format'], 20)}' (expected 1)")
    if "implementer" in fields and fields["implementer"] not in ROLES:
        errors.append(f"unknown implementer '{clip(fields['implementer'], 40)}'")
    if "risk" in fields:
        _, risk_errors = parse_risk_list(fields["risk"])
        errors.extend(risk_errors)
    for key in ("code-review", "qa"):
        if key in fields and fields[key] not in BOOLEANS:
            errors.append(f"unknown value '{clip(fields[key], 20)}' for {key}")
    return fields, errors


def parse_task_file(path: str, rel_path: str, number: str) -> TaskRecord:
    record = TaskRecord(rel_path=rel_path, number=number)
    lines, read_error = read_lines(path)
    if read_error is not None:
        record.errors.append(f"unreadable ({read_error})")
        return record
    header_end = len(lines)
    for index, line in enumerate(lines):
        if line.startswith("## "):
            header_end = index
            break
    header = lines[:header_end]
    record.flow_lines = [line for line in header if line.startswith(FLOW_KEY_PREFIX)]
    if len(header) < 4:
        record.errors.append("header is shorter than 4 lines (missing **Status:** at line 4)")
    elif not header[3].startswith("**Status:**"):
        record.errors.append("line 4 must start with '**Status:**'")
    for line in header:
        if line.startswith(CATEGORY_PREFIX):
            record.category = line[len(CATEGORY_PREFIX):].strip()
            break
    flow_idxs = [i for i, line in enumerate(header) if line.startswith(FLOW_KEY_PREFIX)]
    if not flow_idxs:
        record.errors.append("missing **Flow:** record at line 5")
        return record
    if len(flow_idxs) > 1:
        positions = ", ".join(str(i + 1) for i in flow_idxs)
        record.errors.append(f"duplicate **Flow:** record in header (lines {positions})")
        return record
    idx = flow_idxs[0]
    line = header[idx]
    if idx != 4:
        record.errors.append(f"**Flow:** record must be line 5 (found line {idx + 1})")
    fields, flow_errors = parse_flow_record(line)
    record.errors.extend(flow_errors)
    if line.startswith(FLOW_PREFIX):
        record.flow_body = line[len(FLOW_PREFIX):]
    if not record.errors:
        record.fields = fields
    return record


def check_v2(record: TaskRecord) -> list[str]:
    if record.fields is None or record.fields.get("implementer") != "tech-writer":
        return []
    errors: list[str] = []
    if record.category != "documentation":
        errors.append("implementer=tech-writer requires **Developer category:** documentation")
    if (record.fields.get("risk") != "none"
            or record.fields.get("code-review") != "no"
            or record.fields.get("qa") != "no"):
        errors.append(
            "implementer=tech-writer requires the doc preset risk=none code-review=no qa=no")
    return errors


def parse_decomposition(lines: list[str]) -> tuple[dict[str, DecompTask], list[str]]:
    errors: list[str] = []
    blocks: list[tuple[str, list[str]]] = []
    current_number: str | None = None
    current_lines: list[str] = []
    for line in lines:
        match = TASK_HEADING_RE.match(line)
        if match:
            if current_number is not None:
                blocks.append((current_number, current_lines))
            current_number = match.group(1)
            current_lines = []
            continue
        if current_number is not None and (line.startswith("## ") or line.startswith("### ")):
            blocks.append((current_number, current_lines))
            current_number = None
            current_lines = []
            continue
        if current_number is not None:
            current_lines.append(line)
    if current_number is not None:
        blocks.append((current_number, current_lines))
    tasks: dict[str, DecompTask] = {}
    for number, block in blocks:
        if number in tasks:
            errors.append(f"duplicate '### Task {number}' block")
            continue
        item = DecompTask()
        flow_lines = [line for line in block if line.startswith("- **Flow:**")]
        if not flow_lines:
            item.problems.append(f"missing '- **Flow:**' line in task {number} block")
        elif len(flow_lines) > 1:
            item.problems.append(f"duplicate '- **Flow:**' lines in task {number} block")
            item.flow_line = flow_lines[0]
        else:
            item.flow_line = flow_lines[0]
            if flow_lines[0].startswith(DECOMPOSITION_FLOW_PREFIX):
                item.flow_body = flow_lines[0][len(DECOMPOSITION_FLOW_PREFIX):]
            else:
                item.problems.append(f"malformed '- **Flow:**' line in task {number} block")
        tasks[number] = item
    return tasks, errors


def expected_gates(risk: str, code_review: str, qa: str) -> list[str]:
    gates = ["goal"]
    if risk != "none":
        gates.append("security")
    if code_review == "yes":
        gates.append("code")
    if qa == "yes":
        gates.append("qa")
    return gates


def split_sections(lines: list[str]) -> list[tuple[str, int, list[str]]]:
    sections: list[tuple[str, int, list[str]]] = []
    name: str | None = None
    start = 0
    content: list[str] = []
    for index, line in enumerate(lines):
        if line.startswith("## "):
            if name is not None:
                sections.append((name, start, content))
            name = line[3:].rstrip("\r")
            start = index
            content = []
        elif name is not None:
            content.append(line)
    if name is not None:
        sections.append((name, start, content))
    return sections


def parse_snapshot_line(line: str) -> tuple[SnapshotRecord | None, str | None, list[str]]:
    bad_char = next((ch for ch in line if not (0x20 <= ord(ch) <= 0x7E)), None)
    if bad_char is not None:
        return None, None, [f"forbidden character U+{ord(bad_char):04X} in Task flows line"]
    if not line.startswith("- "):
        return None, None, ["malformed Task flows line: must start with '- task='"]
    parts = line[2:].split(" | ")
    if len(parts) != 8:
        return None, None, [
            f"malformed Task flows line: expected 8 ' | '-separated fields (got {len(parts)})"]
    errors: list[str] = []
    values: dict[str, str] = {}
    for index, key in enumerate(SNAPSHOT_KEYS):
        part = parts[index]
        name, sep, value = part.partition("=")
        if sep != "=":
            errors.append(f"field {index + 1} must be '{key}=<value>'")
            continue
        if name != key:
            errors.append(f"field {index + 1} must be '{key}', got '{clip(name, 40)}'")
            continue
        if "=" in value:
            errors.append(f"field '{key}' has extra text after '='")
            continue
        values[key] = value
    if len(values) != 8:
        return None, None, errors
    number: str | None = None
    if re.fullmatch(r"[0-9]{2}", values["task"]):
        number = values["task"]
    else:
        errors.append(f"invalid task number '{clip(values['task'], 20)}'")
    if values["implementer"] not in ROLES:
        errors.append(f"unknown implementer '{clip(values['implementer'], 40)}'")
    _, risk_errors = parse_risk_list(values["risk"])
    errors.extend(risk_errors)
    for key in ("code-review", "qa"):
        if values[key] not in BOOLEANS:
            errors.append(f"unknown value '{clip(values[key], 20)}' for {key}")
    if values["state"] not in STATES:
        errors.append(f"unknown state '{clip(values['state'], 30)}'")
    round_num = -1
    if re.fullmatch(r"[0-9]+", values["round"]):
        try:
            round_num = int(values["round"])
        except ValueError:
            errors.append(f"invalid round '{clip(values['round'], 20)}'")
    else:
        errors.append(f"invalid round '{clip(values['round'], 20)}'")
    gate_map: dict[str, str] = {}
    gate_order: list[str] = []
    gate_text = values["gates"]
    if gate_text == "":
        errors.append("empty gates field")
    for token in gate_text.split(" ") if gate_text else []:
        gate, sep, value = token.partition(":")
        if sep != ":" or gate == "" or value == "" or ":" in value:
            errors.append(f"malformed gate entry '{clip(token, 40)}'")
            continue
        if gate not in GATE_ORDER:
            errors.append(f"unknown gate '{clip(gate, 20)}'")
            continue
        if gate in gate_map:
            errors.append(f"duplicate gate '{gate}'")
            continue
        if value != "pending" and value not in SNAPSHOT_TOKENS[gate]:
            errors.append(f"unknown token '{clip(value, 30)}' for gate {gate}")
            continue
        gate_map[gate] = value
        gate_order.append(gate)
    if errors or number is None:
        return None, number, errors
    fields = {key: values[key] for key in ("implementer", "risk", "code-review", "qa")}
    record = SnapshotRecord(
        number=number, fields=fields, state=values["state"], round=round_num,
        gates=gate_map, gate_order=gate_order,
    )
    return record, number, []


def parse_task_flows(content: list[str]) -> tuple[
        list[SnapshotRecord], set[str], list[str], bool]:
    errors: list[str] = []
    records: list[SnapshotRecord] = []
    seen: set[str] = set()
    start: int | None = None
    for index, line in enumerate(content):
        if line.strip() != "":
            start = index
            break
    if start is None:
        return [], set(), ["Task flows section is empty (missing format=1)"], False
    if content[start] != "format=1":
        return [], set(), [
            f"unknown Task flows format '{clip(content[start], 40)}' (expected format=1)"], False
    for line in content[start + 1:]:
        if line.strip() == "":
            continue
        if line == DATA_CLAUSE:
            continue
        if line.startswith("- task="):
            record, number, line_errors = parse_snapshot_line(line)
            errors.extend(line_errors)
            if number is not None:
                if number in seen:
                    errors.append(f"duplicate Task flows line for task {number}")
                else:
                    seen.add(number)
                    if record is not None:
                        records.append(record)
            continue
        errors.append(f"unexpected line in Task flows: '{clip(line, 60)}'")
    return records, seen, errors, True


def extract_note_token(note: str | None) -> str | None:
    if not note:
        return None
    match = re.match(r"^([A-Z][A-Z_]*)(?![A-Za-z0-9_])", note)
    return match.group(1) if match else None


def parse_ledger(content: list[str], known_tasks: set[str]) -> LedgerState:
    ledger = LedgerState()
    errors = ledger.errors
    for raw_line in content:
        stage_match = STAGE_LINE_RE.match(raw_line)
        if stage_match:
            side = stage_match.group(2)
            stage = stage_match.group(3)
            rest = stage_match.group(4)
            note_match = re.search(r'note="([^"]*)"', rest)
            note = note_match.group(1) if note_match else None
            rest_without_note = rest
            if note_match:
                rest_without_note = rest[:note_match.start()] + " " + rest[note_match.end():]
            task_match = re.search(r"(?:^|\s)task=([^\s]*)", rest_without_note)
            task: str | None = None
            if task_match:
                raw_task = task_match.group(1)
                if re.fullmatch(r"[0-9]{2}", raw_task):
                    task = raw_task
                else:
                    errors.append(
                        f"malformed task= value in {side} {stage} line: '{clip(raw_task, 20)}'")
            if task is not None and task not in known_tasks:
                errors.append(f"ledger line {side} {stage}: task {task} has no task file")
            acceptance = stage == "goal-review" and note == "epic acceptance"
            if task is not None:
                if stage not in PER_TASK_STAGES:
                    errors.append(f"task= on non-per-task stage {stage}")
                if acceptance:
                    errors.append("task= on goal-review epic acceptance line")
            else:
                if stage in ("security-review", "code-review", "qa", "developer"):
                    errors.append(f"missing task= on per-task stage {stage}")
                elif stage == "goal-review" and not acceptance:
                    errors.append("missing task= on per-task stage goal-review")
            if side == "STAGE+":
                if task is not None and stage in PER_TASK_STAGES and not acceptance:
                    open_list = ledger.open_pairs.setdefault(task, [])
                    if stage in open_list:
                        errors.append(
                            f"{side} {stage} task={task}: stage is already open")
                    open_list.append(stage)
                continue
            if task is not None and stage in PER_TASK_STAGES and not acceptance:
                if stage in STAGE_GATE:
                    gate = STAGE_GATE[stage]
                    token = extract_note_token(note)
                    if token is None or token not in STAGE_TOKENS[gate]:
                        errors.append(
                            f"{side} {stage} task={task}: note token is missing or outside "
                            f"the closed set of gate {gate}")
                    valid_token = token if (token is not None and token in STAGE_TOKENS[gate]) else ""
                    ledger.closed_pairs.setdefault(task, []).append((stage, valid_token))
                else:
                    ledger.closed_pairs.setdefault(task, []).append((stage, ""))
                open_list = ledger.open_pairs.get(task, [])
                if stage in open_list:
                    open_list.remove(stage)
                else:
                    errors.append(
                        f"{side} {stage} task={task}: STAGE- without matching STAGE+")
            continue
        pause_match = PAUSE_LINE_RE.match(raw_line)
        if pause_match:
            side = pause_match.group(2)
            kind = pause_match.group(3)
            rest = pause_match.group(4)
            note_match = re.search(r'note="([^"]*)"', rest)
            note = note_match.group(1) if note_match else ""
            planned = "planned pause" in note
            if kind == "user":
                if side == "PAUSE+":
                    ledger.open_user_pauses.append(planned)
                elif ledger.open_user_pauses:
                    was_planned = ledger.open_user_pauses.pop()
                    if not was_planned and not planned:
                        ledger.user_pause_closed = True
            continue
    return ledger


def check_open_pairs(ledger: LedgerState, snapshot_states: dict[str, str],
                     state_rel: str, errors: list[str]) -> None:
    for task in sorted(ledger.open_pairs):
        stages = ledger.open_pairs[task]
        if not stages:
            continue
        task_state = snapshot_states.get(task)
        if task_state in ("ready", "done", "blocked", "cancelled"):
            errors.append(
                f"FAIL: {state_rel}: task {task}: open STAGE pair in state {task_state}")
            continue
        if len(stages) == 1:
            continue
        if len(stages) == 2 and set(stages) == {"goal-review", "security-review"}:
            continue
        errors.append(
            f"FAIL: {state_rel}: task {task}: open runs are limited to one active run "
            "(only the goal+security pair is allowed)")
    return None


def check_archives(root: str, epic: str, snapshot_records: list[SnapshotRecord],
                   errors: list[str]) -> None:
    verdicts_dir_rel = f".ai/sandbox/{epic}/coordinator/verdicts"
    verdicts_dir = os.path.join(root, ".ai", "sandbox", epic, "coordinator", "verdicts")
    entries: list[str] | None
    try:
        entries = sorted(os.listdir(verdicts_dir))
    except OSError:
        entries = None
    for record in sorted(snapshot_records, key=lambda item: item.number):
        if record.state != "done":
            continue
        expected = expected_gates(
            record.fields["risk"], record.fields["code-review"], record.fields["qa"])
        for gate in expected:
            if entries is None:
                errors.append(
                    f"FAIL: {verdicts_dir_rel}: archive directory is missing "
                    f"(needed for {gate} task {record.number})")
                continue
            pattern = re.compile(
                rf"{re.escape(gate)}-task-{record.number}-round-([0-9]+)\.md")
            matching = sorted(
                ((name, int(found.group(1)))
                 for name in entries
                 if (found := pattern.fullmatch(name)) is not None),
                key=lambda item: (item[1], item[0]),
            )
            if not matching:
                errors.append(
                    f"FAIL: {verdicts_dir_rel}: missing archived verdict for "
                    f"{gate} task {record.number}")
                continue
            latest_round = max(round_num for _, round_num in matching)
            latest: list[tuple[str, bool, str]] = []
            for name, round_num in matching:
                file_rel = safe(f"{verdicts_dir_rel}/{name}")
                file_path = os.path.join(verdicts_dir, name)
                lines, read_error = read_lines(file_path)
                if read_error is not None:
                    errors.append(f"FAIL: {file_rel}: unreadable ({read_error})")
                    continue
                binding_lines = [
                    line for line in lines if line.startswith("**Verdict binding:**")]
                if not binding_lines:
                    errors.append(f"FAIL: {file_rel}: missing **Verdict binding:** line")
                    continue
                if len(binding_lines) > 1:
                    errors.append(f"FAIL: {file_rel}: duplicate **Verdict binding:** line")
                    continue
                match = BINDING_RE.match(binding_lines[0])
                if not match:
                    errors.append(
                        f"FAIL: {file_rel}: **Verdict binding:** line does not match the grammar")
                    continue
                b_epic, b_task, b_round, _tree, b_verdict = match.groups()
                binding_ok = True
                if b_epic != epic:
                    errors.append(
                        f"FAIL: {file_rel}: binding epic '{clip(b_epic, 40)}' does not match '{epic}'")
                    binding_ok = False
                if b_task != record.number:
                    errors.append(
                        f"FAIL: {file_rel}: binding task '{b_task}' does not match '{record.number}'")
                    binding_ok = False
                try:
                    parsed_round = int(b_round)
                except ValueError:
                    errors.append(
                        f"FAIL: {file_rel}: binding round '{clip(b_round, 30)}' "
                        "is not a valid integer")
                    binding_ok = False
                else:
                    if parsed_round != round_num:
                        errors.append(
                            f"FAIL: {file_rel}: binding round {b_round} does not match file round {round_num}")
                        binding_ok = False
                if round_num > record.round:
                    errors.append(
                        f"FAIL: {file_rel}: archive round {round_num} exceeds task round {record.round}")
                    binding_ok = False
                if b_verdict not in STAGE_TOKENS[gate]:
                    errors.append(
                        f"FAIL: {file_rel}: binding verdict '{clip(b_verdict, 40)}' is outside "
                        f"the closed set of gate {gate}")
                    binding_ok = False
                if round_num == latest_round:
                    latest.append((file_rel, binding_ok, b_verdict))
            latest_bad = [
                item for item in latest
                if not item[1] or item[2] not in APPROVING[gate]
            ]
            if not latest or latest_bad:
                errors.append(
                    f"FAIL: {verdicts_dir_rel}: no approving archived verdict for "
                    f"{gate} task {record.number} at the latest round")
            snapshot_token = record.gates.get(gate)
            if snapshot_token is None:
                errors.append(
                    f"FAIL: {verdicts_dir_rel}: gate {gate} is missing in snapshot gates "
                    f"for task {record.number}")
                continue
            for file_rel, binding_ok, verdict in latest:
                if binding_ok and verdict in APPROVING[gate] and verdict != snapshot_token:
                    errors.append(
                        f"FAIL: {file_rel}: latest archived verdict '{clip(verdict, 40)}' does "
                        f"not match the snapshot token '{clip(snapshot_token, 30)}' "
                        f"for {gate} task {record.number}")


def check_snapshot(state_rel: str, content: list[str], task_records: dict[str, TaskRecord],
                   task_numbers: set[str], ledger: LedgerState, ledger_present: bool,
                   errors: list[str]) -> list[SnapshotRecord]:
    records, seen, parse_errors, format_ok = parse_task_flows(content)
    errors.extend(f"FAIL: {state_rel}: {error}" for error in parse_errors)
    if format_ok:
        for number in sorted(task_numbers - seen):
            errors.append(
                f"FAIL: {state_rel}: task {number} is missing from Task flows")
        for number in sorted(seen - task_numbers):
            errors.append(
                f"FAIL: {state_rel}: task {number} has no task file")
    for record in sorted(records, key=lambda item: item.number):
        task_record = task_records.get(record.number)
        if task_record is not None and task_record.fields is not None:
            for key in ("implementer", "risk", "code-review", "qa"):
                if record.fields.get(key) != task_record.fields.get(key):
                    errors.append(
                        f"FAIL: {state_rel}: task {record.number}: field {key} differs from task file")
        source = task_record.fields if (task_record is not None and task_record.fields is not None) else record.fields
        expected = expected_gates(source["risk"], source["code-review"], source["qa"])
        if record.gate_order != expected:
            errors.append(
                f"FAIL: {state_rel}: task {record.number}: gates must equal "
                f"{' '.join(expected)} in canonical order")
        gate_items = [(gate, record.gates[gate]) for gate in record.gate_order]
        state = record.state
        for gate, value in gate_items:
            if value in BLOCKED_TOKENS.get(gate, frozenset()) and state != "blocked":
                errors.append(
                    f"FAIL: {state_rel}: task {record.number}: blocked token {value} in state {state}")
        if state in ("ready", "implementing"):
            if record.round != 0 or any(value != "pending" for _, value in gate_items):
                errors.append(
                    f"FAIL: {state_rel}: task {record.number}: state {state} requires "
                    "all gates pending and round=0")
        elif state == "review":
            if (not any(value == "pending" for _, value in gate_items)
                    or any(value in FINDINGS[gate] for gate, value in gate_items)):
                errors.append(
                    f"FAIL: {state_rel}: task {record.number}: state review requires "
                    "at least one pending gate and no findings")
        elif state == "fixing":
            has_findings = any(value in FINDINGS[gate] for gate, value in gate_items)
            if not has_findings and not ledger.user_pause_closed:
                errors.append(
                    f"FAIL: {state_rel}: task {record.number}: state fixing requires "
                    "at least one findings gate or an owner PAUSE user pair")
        elif state == "done":
            if not all(value in APPROVING[gate] for gate, value in gate_items):
                errors.append(
                    f"FAIL: {state_rel}: task {record.number}: state done requires "
                    "every assigned gate approving")
        elif state == "blocked":
            if gate_items and all(value in APPROVING[gate] for gate, value in gate_items):
                errors.append(
                    f"FAIL: {state_rel}: task {record.number}: state blocked cannot have "
                    "every assigned gate approving")
        if ledger_present:
            for gate, value in gate_items:
                if value == "pending":
                    continue
                stage = GATE_STAGE[gate]
                tokens = [token for pair_stage, token in ledger.closed_pairs.get(record.number, [])
                          if pair_stage == stage]
                if not tokens:
                    errors.append(
                        f"FAIL: {state_rel}: task {record.number}: missing closed STAGE(+/-) "
                        f"{stage} task={record.number} pair with note token {value}")
                elif tokens[-1] != value:
                    shown = clip(tokens[-1], 30) if tokens[-1] else "invalid"
                    errors.append(
                        f"FAIL: {state_rel}: task {record.number}: gate {gate}={value} does "
                        f"not match the last closed STAGE(+/-) {stage} task={record.number} "
                        f"pair token '{shown}'")
    return records


def validate(root: str, epic: str) -> list[str]:
    errors: list[str] = []
    if not os.path.isdir(root):
        return ["FAIL: <root>: project root is not a directory"]
    if not EPIC_RE.fullmatch(epic):
        return [f"FAIL: <epic>: invalid epic slug '{clip(epic, 40)}'"]
    tasks_dir_rel = f".ai/tasks/{epic}"
    tasks_dir = os.path.join(root, ".ai", "tasks", epic)
    if not os.path.isdir(tasks_dir):
        return [f"FAIL: {tasks_dir_rel}: task directory is missing"]
    try:
        names = sorted(os.listdir(tasks_dir))
    except OSError as exc:
        return [f"FAIL: {tasks_dir_rel}: unreadable ({type(exc).__name__})"]
    by_number: dict[str, list[str]] = {}
    malformed: list[str] = []
    for name in names:
        if not name.endswith(".md"):
            continue
        match = TASK_FILE_RE.fullmatch(name)
        if not match:
            if TASK_PREFIX_RE.match(name):
                malformed.append(
                    f"FAIL: {tasks_dir_rel}: malformed task file name '{clip(name, 120)}'")
            continue
        by_number.setdefault(match.group(1), []).append(name)
    errors.extend(malformed)
    if not by_number:
        if errors:
            return errors
        return [f"FAIL: {tasks_dir_rel}: no task files found"]
    for number in sorted(by_number):
        files = by_number[number]
        if len(files) > 1:
            listed = ", ".join(safe(name) for name in files)
            errors.append(
                f"FAIL: {tasks_dir_rel}: duplicate task files for {number}: {listed}")
    task_records: dict[str, TaskRecord] = {}
    raw_flow_lines: list[tuple[str, str]] = []
    for number in sorted(by_number):
        for name in by_number[number]:
            rel_path = safe(f"{tasks_dir_rel}/{name}")
            path = os.path.join(tasks_dir, name)
            record = parse_task_file(path, rel_path, number)
            errors.extend(f"FAIL: {rel_path}: {error}" for error in record.errors)
            errors.extend(f"FAIL: {rel_path}: {error}" for error in check_v2(record))
            raw_flow_lines.extend((rel_path, line) for line in record.flow_lines)
            if len(by_number[number]) == 1:
                task_records[number] = record
    task_numbers = set(by_number)
    decomp_rel = f".ai/decomposition/{epic}-decomposition.md"
    decomp_path = os.path.join(root, ".ai", "decomposition", f"{epic}-decomposition.md")
    decomp_tasks: dict[str, DecompTask] | None = None
    decomp_lines, decomp_error = read_lines(decomp_path)
    if decomp_error is not None:
        errors.append(f"FAIL: {decomp_rel}: unreadable ({decomp_error})")
    else:
        decomp_tasks, decomp_errors = parse_decomposition(decomp_lines)
        errors.extend(f"FAIL: {decomp_rel}: {error}" for error in decomp_errors)
        for number in sorted(decomp_tasks):
            item = decomp_tasks[number]
            for problem in item.problems:
                errors.append(f"FAIL: {decomp_rel}: {problem}")
            if item.flow_line is not None:
                raw_flow_lines.append((decomp_rel, item.flow_line))
            if number not in task_numbers:
                errors.append(
                    f"FAIL: {decomp_rel}: task {number} has no task file")
        for number in sorted(task_records):
            record = task_records[number]
            if number not in decomp_tasks:
                errors.append(
                    f"FAIL: {decomp_rel}: missing '### Task {number}' block")
                continue
            item = decomp_tasks[number]
            if record.flow_body is not None and item.flow_body is not None:
                if record.flow_body != item.flow_body:
                    errors.append(
                        f"FAIL: {record.rel_path}: flow record differs from {decomp_rel} "
                        f"(task {number})")
    seen_forbidden: set[tuple[str, str]] = set()
    for rel_path, line in raw_flow_lines:
        for match in FORBIDDEN_RE.finditer(line):
            token = match.group(0).lower()
            key = (rel_path, token)
            if key in seen_forbidden:
                continue
            seen_forbidden.add(key)
            errors.append(
                f"FAIL: {rel_path}: forbidden token '{token}' in flow record")
    state_rel = f".ai/state/{epic}.md"
    state_path = os.path.join(root, ".ai", "state", f"{epic}.md")
    snapshot_records: list[SnapshotRecord] = []
    snapshot_states: dict[str, str] = {}
    ledger = LedgerState()
    ledger_present = False
    if os.path.exists(state_path):
        state_lines, state_error = read_lines(state_path)
        if state_error is not None:
            errors.append(f"FAIL: {state_rel}: unreadable ({state_error})")
        else:
            sections = split_sections(state_lines)
            order: dict[str, int] = {}
            for index, (name, _, _) in enumerate(sections):
                if name not in FIXED_SECTIONS:
                    continue
                if name in order:
                    errors.append(f"FAIL: {state_rel}: duplicate section '## {name}'")
                else:
                    order[name] = index
            if ("Knowledge base receipts" in order and "Task flows" in order
                    and order["Knowledge base receipts"] > order["Task flows"]):
                errors.append(
                    f"FAIL: {state_rel}: section order: '## Task flows' must follow "
                    "'## Knowledge base receipts'")
            if ("Task flows" in order and "Planned pause" in order
                    and order["Task flows"] > order["Planned pause"]):
                errors.append(
                    f"FAIL: {state_rel}: section order: '## Planned pause' must follow "
                    "'## Task flows'")
            if ("Knowledge base receipts" in order and "Planned pause" in order
                    and order["Knowledge base receipts"] > order["Planned pause"]):
                errors.append(
                    f"FAIL: {state_rel}: section order: '## Planned pause' must follow "
                    "'## Knowledge base receipts'")
            if "Timeline ledger" in order and order["Timeline ledger"] != len(sections) - 1:
                errors.append(
                    f"FAIL: {state_rel}: section order: '## Timeline ledger' must be last")
            ledger_content: list[str] | None = None
            taskflows_content: list[str] | None = None
            for name, _, content in sections:
                if name == "Timeline ledger" and ledger_content is None:
                    ledger_content = content
                if name == "Task flows" and taskflows_content is None:
                    taskflows_content = content
            if ledger_content is not None:
                ledger_present = True
                ledger = parse_ledger(ledger_content, task_numbers)
                errors.extend(f"FAIL: {state_rel}: {error}" for error in ledger.errors)
            if taskflows_content is not None:
                snapshot_records = check_snapshot(
                    state_rel, taskflows_content, task_records, task_numbers,
                    ledger, ledger_present, errors)
                for record in snapshot_records:
                    snapshot_states[record.number] = record.state
            if ledger_present:
                check_open_pairs(ledger, snapshot_states, state_rel, errors)
            if snapshot_records:
                check_archives(root, epic, snapshot_records, errors)
    return errors


def fingerprint(root: str) -> str | None:
    if not os.path.isdir(root):
        print("FAIL: <root>: project root is not a directory", file=sys.stderr)
        return None
    try:
        rev = subprocess.run(
            ["git", "-C", root, "rev-parse", "--verify", "HEAD"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=GIT_ENV)
    except OSError as exc:
        print(f"FAIL: git is not available ({type(exc).__name__})", file=sys.stderr)
        return None
    if rev.returncode != 0:
        if not os.path.exists(os.path.join(root, ".git")):
            return "no-git"
        try:
            ref = subprocess.run(
                ["git", "-C", root, "symbolic-ref", "--quiet", "HEAD"],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=GIT_ENV)
        except OSError as exc:
            print(f"FAIL: git is not available ({type(exc).__name__})", file=sys.stderr)
            return None
        if ref.returncode == 0 and not ref.stderr and ref.stdout.startswith(b"refs/"):
            return "no-git"
        print("FAIL: broken git repository", file=sys.stderr)
        return None
    if rev.stderr:
        print("FAIL: git rev-parse wrote to stderr", file=sys.stderr)
        return None
    head = rev.stdout.decode("ascii", errors="replace").strip()
    if not re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", head):
        print("FAIL: git rev-parse returned an unexpected HEAD", file=sys.stderr)
        return None
    try:
        toplevel = subprocess.run(
            ["git", "-C", root, "rev-parse", "--show-toplevel"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=GIT_ENV)
    except OSError as exc:
        print(f"FAIL: git is not available ({type(exc).__name__})", file=sys.stderr)
        return None
    if toplevel.returncode != 0 or toplevel.stderr:
        print("FAIL: git rev-parse --show-toplevel failed", file=sys.stderr)
        return None
    top_text = toplevel.stdout.decode("utf-8", errors="replace").strip()
    if not top_text or os.path.realpath(top_text) != os.path.realpath(root):
        return "no-git"
    try:
        diff_proc = subprocess.Popen(
            ["git", "-C", root, "diff", "HEAD", "--binary", "--full-index",
             "--no-ext-diff", "--no-textconv", "--no-color", "--no-relative",
             "--ignore-submodules=none", "--", ":/", ":(exclude,top).ai"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=GIT_ENV)
    except OSError as exc:
        print(f"FAIL: git is not available ({type(exc).__name__})", file=sys.stderr)
        return None
    with diff_proc:
        diff_pipe = diff_proc.stdout
        stderr_pipe = diff_proc.stderr
        if diff_pipe is None or stderr_pipe is None:
            print("FAIL: git diff output pipes are unavailable", file=sys.stderr)
            return None
        stderr_sink = bytearray()
        drainer = threading.Thread(
            target=drain_capped,
            args=(stderr_pipe, stderr_sink, STDERR_CAPTURE_LIMIT),
            daemon=True)
        drainer.start()
        diff_digest = hash_stream(diff_pipe)
        drainer.join()
        diff_rc = diff_proc.wait()
    if diff_rc != 0 or stderr_sink:
        reason = clip(bytes(stderr_sink).decode("utf-8", errors="replace").strip(), 120)
        if not reason:
            reason = f"exit {diff_rc}"
        print(f"FAIL: git diff failed: {reason}", file=sys.stderr)
        return None
    try:
        listed = subprocess.run(
            ["git", "-C", root, "ls-files", "--others", "--exclude-standard", "-z",
             "--", ":/", ":(exclude,top).ai"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=GIT_ENV)
    except OSError as exc:
        print(f"FAIL: git is not available ({type(exc).__name__})", file=sys.stderr)
        return None
    if listed.returncode != 0 or listed.stderr:
        reason = clip(listed.stderr.decode("utf-8", errors="replace").strip(), 120)
        if not reason:
            reason = f"exit {listed.returncode}"
        print(f"FAIL: git ls-files failed: {reason}", file=sys.stderr)
        return None
    raw_paths = listed.stdout.split(b"\x00")
    if raw_paths and raw_paths[-1] == b"":
        raw_paths.pop()
    raw_paths.sort()
    pairs: list[tuple[bytes, bytes]] = []
    for raw_path in raw_paths:
        display = clip(raw_path.decode("utf-8", errors="backslashreplace"), 80)
        full_path = os.path.join(root, os.fsdecode(raw_path))
        try:
            info = os.lstat(full_path)
        except OSError as exc:
            print(f"FAIL: untracked file {display} is not readable ({type(exc).__name__})",
                  file=sys.stderr)
            return None
        try:
            if stat.S_ISLNK(info.st_mode):
                content_digest = hashlib.sha256(
                    os.fsencode(os.readlink(full_path))).hexdigest()
            elif stat.S_ISREG(info.st_mode):
                with open(full_path, "rb") as handle:
                    content_digest = hash_stream(handle)
            else:
                print(f"FAIL: untracked path {display} is not a regular file",
                      file=sys.stderr)
                return None
        except OSError as exc:
            print(f"FAIL: untracked file {display} is not readable ({type(exc).__name__})",
                  file=sys.stderr)
            return None
        pairs.append((raw_path, content_digest.encode("ascii")))
    digest = hashlib.sha256()
    digest.update(b"flow-fp/v1\n")
    digest.update(diff_digest.encode("ascii"))
    for raw_path, content_digest in pairs:
        digest.update(raw_path)
        digest.update(b"\x00")
        digest.update(content_digest)
    return "sha256:" + digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(prog="check_flow.py")
    sub = parser.add_subparsers(dest="command", required=True)
    validate_parser = sub.add_parser("validate")
    validate_parser.add_argument("--root", required=True)
    validate_parser.add_argument("--epic", required=True)
    fingerprint_parser = sub.add_parser("fingerprint")
    fingerprint_parser.add_argument("--root", required=True)
    args = parser.parse_args()
    if args.command == "validate":
        try:
            errors = validate(args.root, args.epic)
        except (OSError, UnicodeError, ValueError, KeyError, MemoryError) as exc:
            errors = [f"FAIL: <root>: validation failed ({type(exc).__name__})"]
        if errors:
            for error in dict.fromkeys(errors):
                print(error)
            sys.exit(1)
        print(f"OK: check_flow validate {args.epic}: V1-V9 passed.")
        sys.exit(0)
    try:
        result = fingerprint(args.root)
    except (OSError, MemoryError) as exc:
        print(f"FAIL: fingerprint failed ({type(exc).__name__})", file=sys.stderr)
        sys.exit(1)
    if result is None:
        sys.exit(1)
    print(result)
    sys.exit(0)


if __name__ == "__main__":
    main()
