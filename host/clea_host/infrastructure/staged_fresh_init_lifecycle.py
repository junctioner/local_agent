"""Platform-neutral lifecycle for atomic staged database initialization.

The lifecycle deliberately knows nothing about operating-system APIs. A publisher
owns staging creation, identity checks, publication, preservation, and cleanup.
The builder owns SQLite work and must report its transaction outcome explicitly.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Callable, Generic, Protocol, TypeVar, runtime_checkable


T = TypeVar("T")


class CommitState(str, Enum):
    COMMITTED = "committed"
    NOT_COMMITTED = "not_committed"
    AMBIGUOUS = "ambiguous"


@dataclass(frozen=True, slots=True)
class StagedBuildOutcome(Generic[T]):
    """Authoritative result returned by a staging-database builder.

    rollback_verified_empty is meaningful only for NOT_COMMITTED. It must be
    true only after rollback was confirmed and the staging DB was independently
    verified to contain no initialized schema/data.
    """

    commit_state: CommitState
    value: T | None = None
    rollback_verified_empty: bool = False


@dataclass(frozen=True, slots=True)
class StagedFreshInitResult(Generic[T]):
    value: T | None
    published_path: Path


@runtime_checkable
class StagedDatabasePublisherFactory(Protocol):
    """Create a publisher after checking the target without opening it in SQLite."""

    def create(self, target_path: Path) -> "StagedDatabasePublisher": ...


@runtime_checkable
class StagedDatabasePublisher(Protocol):
    @property
    def staging_path(self) -> Path: ...

    def publish(self) -> Path: ...

    def preserve_for_inspection(self) -> Path: ...

    def abort(self) -> None: ...


class StagedLifecycleError(RuntimeError):
    """Base class for staged initialization lifecycle failures."""


class StagedBuildOutcomeUnknown(StagedLifecycleError):
    """The builder failed without a trustworthy commit classification."""


class StagedCommitOutcomeUnknown(StagedLifecycleError):
    """The builder explicitly reported an ambiguous COMMIT outcome."""


class StagedBuildNotCommitted(StagedLifecycleError):
    """The builder proved that the transaction did not commit."""


class StagedPublicationError(StagedLifecycleError):
    """The database committed, but finalization/publication did not complete."""


class StagedCleanupError(StagedLifecycleError):
    """A verified empty staging database could not be safely removed."""


class StagedFreshInitLifecycle:
    """Coordinate build, commit classification, and atomic publication.

    Safety policy:
    * COMMITTED -> publish; preserve staging if publication raises.
    * NOT_COMMITTED + verified empty -> abort staging, then report not committed.
    * NOT_COMMITTED without verified empty -> preserve staging.
    * AMBIGUOUS or an unexpected builder exception -> preserve staging.
    """

    def initialize(
        self,
        *,
        publisher: StagedDatabasePublisher,
        build: Callable[[Path], StagedBuildOutcome[T]],
    ) -> StagedFreshInitResult[T]:
        if not isinstance(publisher, StagedDatabasePublisher):
            raise TypeError("publisher does not implement StagedDatabasePublisher")
        if not callable(build):
            raise TypeError("build must be callable")

        try:
            outcome = build(Path(publisher.staging_path))
        except BaseException as exc:
            self._preserve(publisher, "builder raised before reporting a commit outcome")
            raise StagedBuildOutcomeUnknown(
                "staging build failed without a trustworthy COMMIT classification; staging preserved"
            ) from exc

        if not isinstance(outcome, StagedBuildOutcome):
            self._preserve(publisher, "builder returned an invalid outcome")
            raise StagedBuildOutcomeUnknown(
                "staging builder must return StagedBuildOutcome; staging preserved"
            )

        if outcome.commit_state is CommitState.AMBIGUOUS:
            self._preserve(publisher, "COMMIT outcome is ambiguous")
            raise StagedCommitOutcomeUnknown(
                "staging COMMIT outcome is ambiguous; staging preserved for inspection"
            )

        if outcome.commit_state is CommitState.NOT_COMMITTED:
            if not outcome.rollback_verified_empty:
                self._preserve(publisher, "NOT_COMMITTED was not accompanied by verified-empty evidence")
                raise StagedBuildOutcomeUnknown(
                    "NOT_COMMITTED requires confirmed rollback and verified-empty staging; staging preserved"
                )
            try:
                publisher.abort()
            except BaseException as exc:
                self._preserve(publisher, "verified-empty staging cleanup failed")
                raise StagedCleanupError(
                    "verified-empty staging could not be removed; preservation requested"
                ) from exc
            error = StagedBuildNotCommitted(
                "staging transaction did not commit; verified-empty staging was removed"
            )
            if isinstance(outcome.value, BaseException):
                raise error from outcome.value
            raise error

        if outcome.commit_state is not CommitState.COMMITTED:
            self._preserve(publisher, "builder returned an unsupported commit state")
            raise StagedBuildOutcomeUnknown(
                "builder returned an unsupported commit state; staging preserved"
            )

        try:
            published_path = Path(publisher.publish())
        except BaseException as exc:
            self._preserve(publisher, "COMMITTED staging database could not be published")
            raise StagedPublicationError(
                "staging database committed but publication failed; staging preserved"
            ) from exc

        return StagedFreshInitResult(value=outcome.value, published_path=published_path)

    @staticmethod
    def _preserve(publisher: StagedDatabasePublisher, reason: str) -> None:
        try:
            publisher.preserve_for_inspection()
        except BaseException as exc:
            raise StagedLifecycleError(
                f"{reason}; publisher also failed to preserve staging"
            ) from exc
