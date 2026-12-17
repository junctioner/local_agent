"""Append-only audit event infrastructure."""
from .event_store import AuditEventRepository, AuditEventStoreError, PendingAuditEvent
from .projection_reducer import (
    AuditProjectionReducer,
    ProjectionCursor,
    ProjectionReducerError,
)
from .result_evidence_projection_reducer import AuditResultEvidenceProjectionReducer
from .integrity_checker import (
    AuditIntegrityChecker,
    IntegrityCheckReport,
    IntegrityStatus,
)

__all__ = [
    "AuditEventRepository",
    "AuditEventStoreError",
    "PendingAuditEvent",
    "AuditProjectionReducer",
    "ProjectionCursor",
    "ProjectionReducerError",
    "AuditResultEvidenceProjectionReducer",
    "AuditIntegrityChecker",
    "IntegrityCheckReport",
    "IntegrityStatus",
]
