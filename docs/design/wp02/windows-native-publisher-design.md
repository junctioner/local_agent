# WP02 Fresh Init — Windows Native Publisher Design

Status: **design only**. No Windows publisher implementation or Windows test execution is included in this document.

## 1. Architecture decision

Do not port the Linux `/proc/self/fd` technique to Windows. Python's standard SQLite connection opens the database by pathname; retaining a Windows directory HANDLE does not bind that later pathname open to the same file object.

The Windows design therefore uses:
1. a private per-user staging directory with a protected DACL;
2. a SQLite staging database created only inside that directory;
3. WAL finalization and complete connection closure;
4. file identity revalidation;
5. handle-based, handle-relative, no-replace rename into the target directory.

The target database path must never be opened by SQLite during the build.

## 2. Threat model and explicit boundary

Protect against:
- pre-existing target files (including zero-byte files) and target directories;
- target creation races;
- reparse-point parent components (junctions and symlinks);
- accidental or untrusted cross-user replacement of staging objects;
- COMMIT ambiguity and post-COMMIT publication failure.

The DACL-based private staging directory does **not** protect against a hostile process running as the same Windows user with equivalent rights. That threat requires a separate broker/service identity or a handle-based SQLite VFS and is outside this design's stated boundary. The implementation must not claim protection against same-principal attackers.

## 3. Native API contract

### 3.1 Validate and pin target parent

- Open each parent component with `CreateFileW`, using `FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OPEN_REPARSE_POINT`.
- Request only required access (`FILE_READ_ATTRIBUTES`, directory listing, `SYNCHRONIZE`) and use compatible sharing.
- Query `FileAttributeTagInfo` with `GetFileInformationByHandleEx`.
- Reject reparse points and non-directory components.
- Retain the final parent HANDLE until publication completes.
- Use a small native helper for handle-relative name operations. A pathname `Path.exists()` check is advisory only and cannot be the security decision.

### 3.2 Create private staging directory

- Create a unique directory under the application's per-user data root.
- Apply a protected DACL (no inherited ACEs) granting required access only to the current user SID and SYSTEM.
- Reopen with `FILE_FLAG_OPEN_REPARSE_POINT`; validate directory type, reparse-point absence, owner and DACL.
- Create the staging database with `CREATE_NEW` semantics and a restrictive DACL. Retain its HANDLE and record volume serial + file ID.
- SQLite still opens the staging pathname. This is acceptable only under the stated cross-user threat model and only while the staging directory DACL is verified and protected. Revalidate file identity after SQLite closes.

### 3.3 Finalize SQLite

1. Apply migrations and Genesis writes in the single planned transaction.
2. Classify COMMIT as COMMITTED / NOT_COMMITTED / AMBIGUOUS after closing the write connection and performing read-only inspection.
3. For COMMITTED, reopen staging, run `PRAGMA wal_checkpoint(TRUNCATE)`, require no busy frames, switch journal mode to DELETE, then close all connections.
4. Require absence of `-wal`, `-shm`, and `-journal` sidecars.
5. Flush the database file with `FlushFileBuffers`.
6. Revalidate file ID, volume serial and regular-file attributes through the retained file HANDLE.

### 3.4 Publish without replacement

Use `SetFileInformationByHandle` with `FileRenameInfoEx` and a correctly sized `FILE_RENAME_INFO`-compatible buffer:
- source: retained staging file HANDLE opened with DELETE access;
- `RootDirectory`: retained target-parent HANDLE;
- `FileName`: target basename as UTF-16;
- flags: **zero**; do not set any replace-existing flag.

The native implementation must confirm the exact SDK structure layout, information-class value, minimum supported Windows version, and filesystem semantics against current Microsoft documentation and Windows SDK headers. If the target exists, rename must fail. No replace-style fallback is permitted.

After success, query the target relative to the pinned parent and verify that its volume serial and file ID equal the original staging identity. Flush metadata where supported and document the actual durability guarantee for the supported filesystem; do not claim universal directory-fsync equivalence.

### 3.5 Failure rules

- Before COMMIT: delete staging only after rollback and empty-state verification.
- COMMIT ambiguous: preserve staging for inspection.
- COMMIT confirmed but checkpoint, close, validation or rename fails: preserve.
- Existing target: refuse before SQLite opens any database.
- Target appears during publication: no-replace rename fails; preserve staging.
- Unsupported API or filesystem behavior: fail closed.

## 4. Platform-neutral lifecycle interface

```python
class StagedDatabasePublisher(Protocol):
    @property
    def staging_path(self) -> Path: ...
    def publish(self) -> Path: ...
    def preserve_for_inspection(self) -> Path: ...
    def abort(self) -> None: ...
```

Factory selection:
- Linux: existing Linux publisher, with its explicit `/proc/self/fd` requirement.
- Windows: `WindowsStagedDatabasePublisher`.
- Other platforms: fail closed.

The lifecycle owns COMMIT outcome classification and preservation policy. The publisher owns staging identity, target no-overwrite publication and cleanup. Do not hide platform checks inside the lifecycle.

## 5. Windows 11 acceptance matrix

| ID | Test | Required outcome |
|---|---|---|
| W01 | Existing target database | Refuse before SQLite open |
| W02 | Existing zero-byte target | Refuse; target unchanged |
| W03 | Existing target directory | Refuse |
| W04 | Target created after precheck | No-replace rename fails; target unchanged |
| W05 | Parent component is junction | Refuse |
| W06 | Parent component is symlink | Refuse |
| W07 | Staging directory identity changed | Refuse publication |
| W08 | Staging file identity changed | Refuse publication |
| W09 | WAL sidecars exist after build | Checkpoint/DELETE; no sidecars at publish |
| W10 | COMMIT outcome ambiguous | Preserve staging |
| W11 | COMMIT confirmed, rename fails | Preserve staging |
| W12 | Two concurrent initializers | At most one target publication |
| W13 | Reparse point introduced during operation | No publication |
| W14 | Unsupported filesystem | Fail closed |
| W15 | Unicode and long target names | Correct behavior or explicit refusal |
| W16 | DACL inheritance present on parent | Staging DACL remains protected |

## 6. Implementation sequence

1. Verify API contracts against Windows SDK headers and Microsoft documentation.
2. Implement HANDLE wrappers and DACL inspection.
3. Implement component-by-component reparse-point rejection.
4. Implement private staging directory and file creation.
5. Implement handle-relative target checks and no-replace rename.
6. Implement identity and SQLite sidecar verification.
7. Run W01–W16 on Windows 11.
8. Integrate with the staged lifecycle and real WP02 runner.
9. Execute the five real migrations on the exact SQLite 3.37.0 runtime.

## 7. Non-claims

This is not executable Windows support. It does not prove the correctness of native API structures, does not certify filesystem durability, and does not replace Windows 11 execution of W01–W16. Linux v12 tests do not validate this Windows design.
