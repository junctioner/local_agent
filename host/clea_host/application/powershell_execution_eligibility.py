"""Host-side integrity checks for PowerShell code-block execution candidates.

This module is deliberately pure: it never authorizes, persists, or executes.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import hmac
import json
import re
from typing import Any

MAX_POWERSHELL_SCRIPT_BYTES = 64 * 1024
_SHA256_RE = re.compile(r"^[a-f0-9]{64}$")


@dataclass(frozen=True, slots=True)
class PowerShellEligibilityResult:
    eligible: bool
    code: str
    task_digest: str | None = None
    script_sha256: str | None = None


def inspect_powershell_execution_eligibility(
    *,
    canonical_payload_json: str,
    stored_task_digest: str,
    expected_task_digest: str,
    source_type: str,
    expected_script_sha256: str,
) -> PowerShellEligibilityResult:
    """Validate a stored immutable task revision without returning its script."""
    if source_type != "extension_request":
        return PowerShellEligibilityResult(False, "TASK_SOURCE_NOT_ALLOWED")
    if (not isinstance(stored_task_digest, str)
            or not _SHA256_RE.fullmatch(stored_task_digest)
            or not isinstance(expected_task_digest, str)
            or not _SHA256_RE.fullmatch(expected_task_digest)):
        return PowerShellEligibilityResult(False, "TASK_DIGEST_INVALID")
    if not hmac.compare_digest(stored_task_digest, expected_task_digest):
        return PowerShellEligibilityResult(False, "TASK_DIGEST_MISMATCH")
    if (not isinstance(expected_script_sha256, str)
            or not _SHA256_RE.fullmatch(expected_script_sha256)):
        return PowerShellEligibilityResult(False, "SCRIPT_DIGEST_INVALID", stored_task_digest)
    if not isinstance(canonical_payload_json, str) or not canonical_payload_json:
        return PowerShellEligibilityResult(False, "TASK_PAYLOAD_INVALID", stored_task_digest)
    try:
        task: Any = json.loads(canonical_payload_json)
    except (TypeError, ValueError):
        return PowerShellEligibilityResult(False, "TASK_PAYLOAD_INVALID", stored_task_digest)
    if type(task) is not dict:
        return PowerShellEligibilityResult(False, "TASK_PAYLOAD_INVALID", stored_task_digest)
    if task.get("task_type") != "command":
        return PowerShellEligibilityResult(False, "TASK_TYPE_NOT_ALLOWED", stored_task_digest)
    if task.get("executor") != "powershell":
        return PowerShellEligibilityResult(False, "TASK_EXECUTOR_NOT_ALLOWED", stored_task_digest)
    if task.get("action") != "run_script":
        return PowerShellEligibilityResult(False, "TASK_ACTION_NOT_ALLOWED", stored_task_digest)
    parameters = task.get("parameters")
    script = parameters.get("script") if type(parameters) is dict else None
    if not isinstance(script, str) or not script.strip():
        return PowerShellEligibilityResult(False, "SCRIPT_INVALID", stored_task_digest)
    try:
        script_bytes = script.encode("utf-8", errors="strict")
    except UnicodeEncodeError:
        return PowerShellEligibilityResult(False, "SCRIPT_ENCODING_INVALID", stored_task_digest)
    if len(script_bytes) > MAX_POWERSHELL_SCRIPT_BYTES:
        return PowerShellEligibilityResult(False, "SCRIPT_TOO_LARGE", stored_task_digest)
    metadata = task.get("metadata")
    if type(metadata) is not dict or metadata.get("source_kind") != "powershell_code_block":
        return PowerShellEligibilityResult(False, "TASK_SOURCE_KIND_NOT_ALLOWED", stored_task_digest)
    actual_script_digest = hashlib.sha256(script_bytes).hexdigest()
    if not hashlib.compare_digest(actual_script_digest, expected_script_sha256):
        return PowerShellEligibilityResult(False, "SCRIPT_DIGEST_MISMATCH", stored_task_digest, actual_script_digest)
    return PowerShellEligibilityResult(
        True, "POWERSHELL_CODE_BLOCK_ELIGIBLE", stored_task_digest, actual_script_digest
    )
