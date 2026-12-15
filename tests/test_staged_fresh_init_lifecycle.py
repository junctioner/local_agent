from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from host.clea_host.infrastructure.staged_fresh_init_lifecycle import (
    CommitState,
    StagedBuildNotCommitted,
    StagedBuildOutcome,
    StagedBuildOutcomeUnknown,
    StagedCleanupError,
    StagedCommitOutcomeUnknown,
    StagedFreshInitLifecycle,
    StagedPublicationError,
)


class FakePublisher:
    def __init__(self, root: Path) -> None:
        self._staging_path = root / "staging.db"
        self.published_path = root / "target.db"
        self.calls: list[str] = []
        self.fail_publish = False
        self.fail_abort = False
        self.fail_preserve = False

    @property
    def staging_path(self) -> Path:
        return self._staging_path

    def publish(self) -> Path:
        self.calls.append("publish")
        if self.fail_publish:
            raise OSError("simulated publish failure")
        return self.published_path

    def preserve_for_inspection(self) -> Path:
        self.calls.append("preserve")
        if self.fail_preserve:
            raise OSError("simulated preserve failure")
        return self._staging_path

    def abort(self) -> None:
        self.calls.append("abort")
        if self.fail_abort:
            raise OSError("simulated abort failure")


class StagedFreshInitLifecycleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.publisher = FakePublisher(self.root)
        self.lifecycle = StagedFreshInitLifecycle()

    def test_committed_build_publishes_and_returns_value(self) -> None:
        result = self.lifecycle.initialize(
            publisher=self.publisher,
            build=lambda path: StagedBuildOutcome(CommitState.COMMITTED, value="db-ready"),
        )
        self.assertEqual(result.value, "db-ready")
        self.assertEqual(result.published_path, self.root / "target.db")
        self.assertEqual(self.publisher.calls, ["publish"])

    def test_builder_receives_only_publisher_staging_path(self) -> None:
        seen: list[Path] = []
        self.lifecycle.initialize(
            publisher=self.publisher,
            build=lambda path: (
                seen.append(path)
                or StagedBuildOutcome(CommitState.COMMITTED)
            ),
        )
        self.assertEqual(seen, [self.root / "staging.db"])

    def test_not_committed_verified_empty_aborts(self) -> None:
        with self.assertRaises(StagedBuildNotCommitted):
            self.lifecycle.initialize(
                publisher=self.publisher,
                build=lambda _: StagedBuildOutcome(
                    CommitState.NOT_COMMITTED, rollback_verified_empty=True
                ),
            )
        self.assertEqual(self.publisher.calls, ["abort"])

    def test_not_committed_without_empty_proof_preserves(self) -> None:
        with self.assertRaises(StagedBuildOutcomeUnknown):
            self.lifecycle.initialize(
                publisher=self.publisher,
                build=lambda _: StagedBuildOutcome(CommitState.NOT_COMMITTED),
            )
        self.assertEqual(self.publisher.calls, ["preserve"])

    def test_ambiguous_commit_preserves(self) -> None:
        with self.assertRaises(StagedCommitOutcomeUnknown):
            self.lifecycle.initialize(
                publisher=self.publisher,
                build=lambda _: StagedBuildOutcome(CommitState.AMBIGUOUS),
            )
        self.assertEqual(self.publisher.calls, ["preserve"])

    def test_unexpected_builder_exception_preserves(self) -> None:
        def fail(_: Path):
            raise OSError("simulated SQLite failure")

        with self.assertRaises(StagedBuildOutcomeUnknown):
            self.lifecycle.initialize(publisher=self.publisher, build=fail)
        self.assertEqual(self.publisher.calls, ["preserve"])

    def test_invalid_builder_result_preserves(self) -> None:
        with self.assertRaises(StagedBuildOutcomeUnknown):
            self.lifecycle.initialize(
                publisher=self.publisher,
                build=lambda _: "not-an-outcome",
            )
        self.assertEqual(self.publisher.calls, ["preserve"])

    def test_publish_failure_preserves_committed_staging(self) -> None:
        self.publisher.fail_publish = True
        with self.assertRaises(StagedPublicationError):
            self.lifecycle.initialize(
                publisher=self.publisher,
                build=lambda _: StagedBuildOutcome(CommitState.COMMITTED),
            )
        self.assertEqual(self.publisher.calls, ["publish", "preserve"])

    def test_abort_failure_requests_preservation(self) -> None:
        self.publisher.fail_abort = True
        with self.assertRaises(StagedCleanupError):
            self.lifecycle.initialize(
                publisher=self.publisher,
                build=lambda _: StagedBuildOutcome(
                    CommitState.NOT_COMMITTED, rollback_verified_empty=True
                ),
            )
        self.assertEqual(self.publisher.calls, ["abort", "preserve"])

    def test_preservation_failure_is_not_silently_ignored(self) -> None:
        self.publisher.fail_preserve = True
        with self.assertRaises(RuntimeError):
            self.lifecycle.initialize(
                publisher=self.publisher,
                build=lambda _: StagedBuildOutcome(CommitState.AMBIGUOUS),
            )
        self.assertEqual(self.publisher.calls, ["preserve"])


if __name__ == "__main__":
    unittest.main()
