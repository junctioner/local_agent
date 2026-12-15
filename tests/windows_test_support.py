"""Choose a temporary root whose complete ACL chain satisfies WP02 policy.

No ACLs are changed. Candidate roots are accepted only after the production
Windows parent-chain verifier accepts both the candidate and the created
temporary directory.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any


def secure_windows_temp_directory() -> Any:
    """Return a TemporaryDirectory under a production-policy-approved root."""
    if os.name != "nt":
        return tempfile.TemporaryDirectory()

    from host.clea_host.infrastructure.windows_native_path_guard import (
        open_pinned_local_ntfs_parent,
    )
    from host.clea_host.infrastructure.windows_native_staging import (
        _advapi32,
        _current_user_sid,
        _kernel32,
        verify_directory_chain_protection,
    )

    sid = _current_user_sid(_advapi32(), _kernel32())
    candidates = (Path("C:/"), Path.home(), Path(tempfile.gettempdir()))
    seen: set[str] = set()
    failures: list[str] = []

    for candidate in candidates:
        key = str(candidate).casefold()
        if key in seen or not candidate.is_dir():
            continue
        seen.add(key)

        parent = None
        try:
            parent, _ = open_pinned_local_ntfs_parent(candidate / ".clea-acl-probe")
            verify_directory_chain_protection(parent, sid)
        except Exception as exc:
            failures.append(f"{candidate}: {type(exc).__name__}: {exc}")
            continue
        finally:
            if parent is not None:
                parent.close()

        temporary = None
        try:
            temporary = tempfile.TemporaryDirectory(
                dir=str(candidate), prefix=".clea-wp02-test-"
            )
            probe = None
            try:
                probe, _ = open_pinned_local_ntfs_parent(
                    Path(temporary.name) / ".clea-acl-probe"
                )
                verify_directory_chain_protection(probe, sid)
            finally:
                if probe is not None:
                    probe.close()
            return temporary
        except Exception as exc:
            if temporary is not None:
                temporary.cleanup()
            failures.append(
                f"{candidate} (created temp ACL): {type(exc).__name__}: {exc}"
            )

    detail = " | ".join(failures) if failures else "no existing candidate roots"
    raise RuntimeError(
        "No temporary root satisfies the Windows native publisher ACL policy; "
        "the test will not weaken ACL checks. " + detail
    )
