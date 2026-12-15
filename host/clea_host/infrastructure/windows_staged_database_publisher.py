"""Production Windows x64 / local NTFS staged publisher for WP02 Fresh Init.

The publisher owns all native handles from parent pinning through publication.
SQLite receives only the private staging pathname. The requested target path is
never opened by SQLite and publication is a handle-relative no-replace rename.
"""
from __future__ import annotations

import os
import ntpath
from pathlib import Path

from host.clea_host.infrastructure.staged_fresh_init_lifecycle import (
    StagedDatabasePublisher,
    StagedDatabasePublisherFactory,
)
from host.clea_host.infrastructure.windows_native_path_guard import (
    PinnedWindowsDirectory,
    WindowsPublisherPathError,
    open_pinned_local_ntfs_parent,
    validate_local_ntfs_target_path,
)
from host.clea_host.infrastructure.windows_native_staging import (
    ProtectedStaging,
    WindowsPublicationError,
    WindowsStagingError,
    create_protected_staging,
    publish_no_replace,
)


class WindowsStagedPublisherError(RuntimeError):
    """Windows publisher refused an unsafe target or staging transition."""


class WindowsStagedDatabasePublisher(StagedDatabasePublisher):
    """One-shot publisher for a single target path."""

    def __init__(
        self,
        *,
        target_path: Path,
        target_parent: PinnedWindowsDirectory,
        target_basename: str,
        staging: ProtectedStaging,
    ) -> None:
        self._target_path = target_path
        self._target_parent = target_parent
        self._target_basename = target_basename
        self._staging = staging
        self._state = "staged"

    @property
    def staging_path(self) -> Path:
        if self._state not in ("staged", "preserved"):
            raise WindowsStagedPublisherError(
                f"staging path is unavailable in publisher state {self._state}"
            )
        return Path(self._staging.database_path)

    def publish(self) -> Path:
        if self._state != "staged":
            raise WindowsStagedPublisherError(
                f"publish is invalid in publisher state {self._state}"
            )
        # Runner guarantees all SQLite connections are closed, WAL is
        # checkpointed, DELETE journal mode is active, and sidecars are absent.
        self._assert_no_sidecars(Path(self._staging.database_path))
        self._staging.revalidate()
        try:
            published = Path(publish_no_replace(self._staging, self._target_basename))
        except BaseException:
            # Do not release the retained handles on a failed/uncertain rename.
            # The lifecycle will call preserve_for_inspection().
            raise
        if os.path.normcase(str(published)) != os.path.normcase(str(self._target_path)):
            raise WindowsStagedPublisherError(
                "native publisher returned a path different from the requested target"
            )
        self._state = "published"
        # Rename has succeeded and target identity was verified by the native
        # layer. Close the file and directory handles, then remove only the now
        # empty private staging directory. Failure is surfaced; never roll back
        # or replace the published target.
        self._staging.close()
        try:
            os.rmdir(str(self._staging.directory.path))
        except OSError as exc:
            self._state = "published_cleanup_incomplete"
            self._close_parent()
            raise WindowsStagedPublisherError(
                f"database is published but empty staging directory cleanup failed: {exc}"
            ) from exc
        self._close_parent()
        return published

    def preserve_for_inspection(self) -> Path:
        if self._state == "published":
            return self._target_path
        path = Path(self._staging.database_path)
        # Keep the database and its directory intact; release handles so an
        # operator can inspect/copy the preserved artifact.
        self._staging.close()
        self._close_parent()
        self._state = "preserved"
        return path

    def abort(self) -> None:
        if self._state != "staged":
            raise WindowsStagedPublisherError(
                f"abort is invalid in publisher state {self._state}"
            )
        path = Path(self._staging.database_path)
        self._assert_no_sidecars(path)
        self._staging.revalidate()
        # This method is reachable only after lifecycle has proof of rollback
        # and verified-empty state. Recheck object identity immediately before
        # deletion. The private DACL is the cross-principal race boundary;
        # hostile same-user processes are explicitly outside the threat model.
        if self._staging.published:
            raise WindowsStagedPublisherError("refusing to abort an already published database")
        self._staging.close_database_handle()
        try:
            os.unlink(str(path))
            os.rmdir(str(self._staging.directory.path))
        except OSError as exc:
            self._state = "abort_cleanup_incomplete"
            raise WindowsStagedPublisherError(
                f"verified-empty staging cleanup failed; staging may need inspection: {exc}"
            ) from exc
        finally:
            self._staging.directory.close()
            self._close_parent()
        self._state = "aborted"

    def _close_parent(self) -> None:
        self._target_parent.close()

    @staticmethod
    def _assert_no_sidecars(database_path: Path) -> None:
        for suffix in ("-wal", "-shm", "-journal"):
            if Path(str(database_path) + suffix).exists():
                raise WindowsStagedPublisherError(
                    f"refusing publisher transition while SQLite sidecar exists: {suffix}"
                )


class WindowsStagedDatabasePublisherFactory(StagedDatabasePublisherFactory):
    """Create protected staging beside a target on a local NTFS volume."""

    def create(self, target_path: Path) -> WindowsStagedDatabasePublisher:
        raw = os.fspath(target_path)
        parent_path, basename = validate_local_ntfs_target_path(raw)
        normalized_target = Path(ntpath.join(parent_path, basename))
        # Fast refusal for an already-present file/directory. The no-replace
        # native rename remains authoritative for a concurrent creator.
        if os.path.lexists(str(normalized_target)):
            raise WindowsStagedPublisherError(
                f"Fresh Init target already exists; refusing to modify it: {normalized_target}"
            )
        pinned_parent, checked_basename = open_pinned_local_ntfs_parent(raw)
        try:
            if checked_basename != basename:
                raise WindowsStagedPublisherError("target basename changed during validation")
            if os.path.lexists(str(normalized_target)):
                raise WindowsStagedPublisherError(
                    f"Fresh Init target appeared during publisher setup: {normalized_target}"
                )
            staging = create_protected_staging(pinned_parent, basename)
            return WindowsStagedDatabasePublisher(
                target_path=normalized_target,
                target_parent=pinned_parent,
                target_basename=basename,
                staging=staging,
            )
        except BaseException:
            pinned_parent.close()
            raise
