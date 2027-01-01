"""KUEPER LAB v0.1.0, 2027-01-01. Read-only reconciliation contract.

Offline draft for #193/#194, not a scheduler, network client or dispatch
authority. Caller must supply observations from the exact pinned host/job.
No remote start, deletion, retry of writes, database or credentials.
"""
from dataclasses import dataclass
from enum import Enum
import re
from typing import Callable, Mapping

class State(str, Enum):
    UNKNOWN = "unknown"
    RUNNING = "running"
    VERIFY_PENDING = "verify_pending"
    VERIFIED = "verified"
    FAILED = "failed"
    QUARANTINE = "quarantine"

class ReadState(str, Enum):
    OK = "ok"
    MISSING = "missing"  # explicit not-found, not a transport failure
    TRANSIENT = "transient"
    DENIED = "denied"

@dataclass(frozen=True)
class Read:
    state: ReadState
    value: object = None

@dataclass(frozen=True)
class Decision:
    state: State
    next_action: str

def bounded_read(read: Callable[[], Read], reconnect: Callable[[], bool]) -> Read:
    """At most one reconnect and one additional read. Never use for writes."""
    first = read()
    if first.state is ReadState.TRANSIENT and reconnect():
        return read()
    return first

def valid_hash(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) is not None

def reconcile(*, job_id: str, source_hash: str, expected_files: frozenset[str],
              receipt: Read, verified_hashes: Read, task: Read) -> Decision:
    """Fail closed: only valid receipt + complete independent hash map is success.
    Task value is adapter-normalized 'running', 'terminal_failure',
    'terminal_success', or 'unknown'. terminal_failure requires explicit local
    evidence (exit/diagnostic), never a connector error. A missing task is not
    proof of failure or absence of work. No state authorizes automatic restart.
    """
    if not job_id or not valid_hash(source_hash) or not expected_files:
        raise ValueError("pinned job, source and exact file set required")
    if receipt.state is ReadState.OK:
        r = receipt.value
        if not isinstance(r, Mapping) or r.get("job") != job_id or r.get("generator_sha256") != source_hash:
            return Decision(State.QUARANTINE, "review_receipt_identity")
        files = r.get("files")
        if not isinstance(files, Mapping) or set(files) != expected_files:
            return Decision(State.QUARANTINE, "review_file_set")
        expected = {}
        for name, info in files.items():
            if not isinstance(info, Mapping) or not valid_hash(info.get("sha256")):
                return Decision(State.QUARANTINE, "review_receipt_hash")
            expected[name] = info["sha256"]
        if verified_hashes.state is not ReadState.OK:
            return Decision(State.VERIFY_PENDING, "read_exact_output_hashes")
        if not isinstance(verified_hashes.value, Mapping) or dict(verified_hashes.value) != expected:
            return Decision(State.QUARANTINE, "review_independent_hashes")
        if task.state is ReadState.OK and task.value in ("running", "terminal_failure"):
            return Decision(State.QUARANTINE, "review_conflicting_task_evidence")
        return Decision(State.VERIFIED, "record_receipt_no_restart")
    if receipt.state is not ReadState.MISSING:
        return Decision(State.UNKNOWN, "reconcile_read_only")
    if task.state is ReadState.OK:
        if task.value == "running":
            return Decision(State.RUNNING, "poll_receipt_later")
        if task.value == "terminal_failure":
            return Decision(State.FAILED, "review_local_failure_no_auto_retry")
    return Decision(State.UNKNOWN, "reconcile_receipt_and_task_no_restart")
