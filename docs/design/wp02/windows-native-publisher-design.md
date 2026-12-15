# WP02 Fresh Init — Windows Native Publisher Design

Status: **integrated implementation; Windows Server 2022 / NTFS CI passed**. The production Windows Publisher is connected to the WP02 Fresh Init runner, uses protected same-volume staging and handle-relative no-replace publication, and has passed the current Windows CI matrix. Windows 11 acceptance and physical power-loss durability remain open; the four defined process-crash boundaries have been exercised.

## 1. Architecture decision

Do not port the Linux \`/proc/self/fd\` technique to Windows. Python's standard SQLite connection opens the database by pathname; retaining a Windows directory HANDLE does not bind that later pathname open to the same file object.

The Windows design uses:
1. a private staging directory on the **same local volume as the target**;
2. a protected DACL on the staging directory and staging database;
3. a SQLite staging database created only inside that directory;
4. WAL finalization and complete connection closure;
5. file identity revalidation;
6. handle-based, handle-relative, no-replace rename into the target directory.

The target database path must never be opened by SQLite during the build. The staging directory must be created under a protected directory on the target volume (initially, a private child directory of the target parent). If the target parent cannot safely host a protected staging directory, or the volume cannot be identified and validated, initialization fails closed. A staging directory under AppData is not acceptable unless it is proven to be on the same volume as the target.

## 2. Supported platform profile and threat boundary

Initial supported profile:
- Windows 11 x64.
- Local NTFS only for the first implementation; ReFS may be added only after the complete acceptance suite passes on it.
- Target and staging on the same volume.
- No UNC, SMB, WebDAV, mapped-network, or other network-backed target.
- No cross-volume fallback and no copy-then-delete fallback.

The DACL-based private staging directory protects against cross-user/untrusted-principal replacement. It does **not** protect against a hostile process running as the same Windows user with equivalent rights. That threat requires a separate broker/service identity or a handle-based SQLite VFS and is outside this design. Do not claim same-principal attacker resistance.

## 3. Native API contract

### 3.1 Validate and pin target parent

- Open each existing parent component with \`CreateFileW\`, using \`FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OPEN_REPARSE_POINT\`.
- Query \`FileAttributeTagInfo\` with \`GetFileInformationByHandleEx\`.
- Reject reparse points and non-directory components.
- Retain the final target-parent HANDLE through publication.
- Capture its \`FILE_ID_INFO\` (volume serial + 128-bit file ID); revalidate the handle identity before and after publication.
- A pathname \`Path.exists()\` check is advisory only and cannot be the security decision.
- Reject UNC/network paths before opening the publication path.

### 3.2 Create same-volume private staging

- Create a uniquely named staging subdirectory under the validated target parent, so it is necessarily on the same volume as the destination.
- Require the target parent to have an ACL that prevents untrusted principals from replacing the staging directory entry. If that cannot be established, refuse.
- Apply a protected DACL (no inherited ACEs) granting required access only to the current user SID and SYSTEM.
- Reopen staging directory with \`FILE_FLAG_OPEN_REPARSE_POINT\`; validate directory type, absence of reparse point, owner, DACL, parent identity and volume identity.
- Create the staging database with \`CREATE_NEW\` semantics and a restrictive DACL. Retain its HANDLE and record volume serial + file ID.
- SQLite opens the staging pathname. This is acceptable only under the stated cross-user threat model and only while the staging directory DACL is verified and protected. Revalidate file identity after SQLite closes.
- The target path itself is never opened by SQLite.

### 3.3 Finalize SQLite

1. Apply migrations and Genesis writes in the single planned transaction.
2. Classify COMMIT as COMMITTED / NOT_COMMITTED / AMBIGUOUS after closing the write connection and performing read-only inspection.
3. For COMMITTED, reopen staging, run \`PRAGMA wal_checkpoint(TRUNCATE)\`, require no busy frames, switch journal mode to DELETE, then close all connections.
4. Require absence of \`-wal\`, \`-shm\`, and \`-journal\` sidecars.
5. Flush the database file with \`FlushFileBuffers\` where supported.
6. Revalidate file ID, volume serial, regular-file attributes, staging-directory identity and target-parent identity through retained handles.

\`FlushFileBuffers\` is not proof that the parent directory's later rename metadata is power-loss durable. Do not claim directory-entry durability solely from this call.

### 3.4 Publish without replacement

Use the NT native `NtSetInformationFile` entry point with `FileRenameInformationEx` (NT `FILE_INFORMATION_CLASS` value **65**) and the Windows SDK `FILE_RENAME_INFO` layout:
- source: retained staging file HANDLE opened with DELETE access;
- `RootDirectory`: a separately opened target-parent HANDLE with `FILE_LIST_DIRECTORY | FILE_TRAVERSE | FILE_READ_ATTRIBUTES`, revalidated against the pinned parent file identity;
- `FileName`: validated simple destination basename as UTF-16;
- Ex `Flags`: exactly zero; do not set `FILE_RENAME_REPLACE_IF_EXISTS`;
- `FileNameLength`: UTF-16 byte count, excluding the NUL terminator;
- buffer allocation/field placement: SDK-compatible structure layout, x64 offset assertions, and a buffer at least `sizeof(FILE_RENAME_INFO_EX) + FileNameLength`;
- status: treat negative NTSTATUS as failure; do not translate an uncertain result into a success claim.

**Observed API distinction:** on the Windows Server 2022 x64 / NTFS CI runner, `SetFileInformationByHandle` with a non-NULL `RootDirectory` returned `ERROR_INVALID_PARAMETER (87)` for both `FileRenameInfoEx` and the legacy relative rename class. The absolute-path diagnostic succeeded, but is not an acceptable publication path. The same relative-name structure and pinned directory handle succeeded through `NtSetInformationFile(FileRenameInformationEx)`; the implementation therefore uses the native entry point and retains the handle-relative design.

A destination collision must fail. No replace-style, absolute-path, copy, or cross-volume fallback is permitted. Unsupported native information class/filesystem behavior fails closed.

### 3.5 Failure rules

- Before COMMIT: delete staging only after rollback and empty-state verification.
- COMMIT ambiguous: preserve staging for inspection.
- COMMIT confirmed but checkpoint, close, validation or rename fails: preserve staging.
- Existing target: refuse before SQLite opens any database.
- Target appears during publication: no-replace rename fails; preserve staging.
- Parent/staging identity or DACL changes: refuse publication.
- Unsupported API, filesystem, volume identity, or path type: fail closed.

## 4. Platform-neutral lifecycle interface

The lifecycle owns the build/commit outcome and maps it to publisher actions. The publisher owns staging placement, native identity checks, no-replace publication and cleanup.

\`\`\`python
class StagedDatabasePublisher(Protocol):
    @property
    def staging_path(self) -> Path: ...
    def publish(self) -> Path: ...
    def preserve_for_inspection(self) -> Path: ...
    def abort(self) -> None: ...
\`\`\`

Required lifecycle outcomes:
- \`COMMITTED\`: finalize SQLite, then publish. Any finalize/publish failure preserves staging.
- \`NOT_COMMITTED\`: rollback must be confirmed and the staging database must be verified empty before abort/cleanup.
- \`AMBIGUOUS\`: preserve staging; never delete it automatically.
- Any exception after confirmed COMMIT: preserve staging.

Factory selection:
- Linux: POSIX publisher with explicit \`/proc/self/fd\` support.
- Windows: Windows native publisher as specified here.
- Other platforms: fail closed.

Do not hide platform checks inside the lifecycle. Do not let repositories own transactions or commit.

## 5. Windows 11 x64 acceptance matrix

| ID | Test | Required outcome |
|---|---|---|
| W01 | Existing target database | Refuse before SQLite opens target |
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
| W16 | Parent DACL permits untrusted staging replacement | Refuse |
| W17 | Staging on another volume | Reject before rename |
| W18 | Same-volume protected staging on NTFS | Handle-relative no-replace rename succeeds |
| W19 | Target collision immediately before rename | Rename fails; original target bytes unchanged |
| W20 | UNC/SMB/network target | Reject before publication |
| W21 | SDK structure ABI | x64 offsets, alignment, buffer sizing and Unicode name validated |
| W22 | Process/power interruption around finalize/rename | Record observed outcomes; make no undocumented durability claim |

## 6. Implementation sequence and status

1. **Complete:** platform-neutral staged lifecycle and deterministic fake-publisher tests (10 tests).
2. **Complete:** WP02 runner builds only in publisher-owned staging; SQLite never opens the requested target path. WAL checkpoint, DELETE journal transition, connection closure and sidecar checks precede publication.
3. **Complete:** Windows x64 path guard, pinned parent identity, protected staging DACL, same-volume staging, parent-chain ACL gate and staging file/directory identity revalidation.
4. **Complete:** NT `NtSetInformationFile(FileRenameInformationEx)` handle-relative no-replace rename, destination identity verification and collision preservation.
5. **Complete:** production Windows Publisher factory and implementation integrated with the real WP02 runner.
6. **In progress:** expand W01–W22 fault/race coverage and perform Windows 11 / NTFS acceptance.
7. **Complete as a separate runtime gate:** exact SQLite 3.37.0 build and whole-database WP02 Fresh Init v1–v6 migration/rollback matrix passed in GitHub Actions run `49514529730`. A later rerun on the current test-only edge-case commits is running independently.

The Windows Server 2022 / NTFS workflow run `49517878250` passed the current 33-test Windows matrix. This is not a Windows 11 acceptance result and does not establish power-loss durability.

## 7. Current repository implementation boundary

The branch contains:
- `host/clea_host/infrastructure/staged_fresh_init_lifecycle.py`: platform-neutral lifecycle and publisher/factory protocols;
- `host/clea_host/infrastructure/wp02_sqlite_fresh_init_runner.py`: staging-only build, COMMIT outcome classification, WAL checkpoint, DELETE journal transition, sidecar rejection, and publication only after successful finalization;
- `host/clea_host/infrastructure/windows_native_path_guard.py`: local-NTFS path validation and pinned parent identity;
- `host/clea_host/infrastructure/windows_native_staging.py`: protected DACL staging, identity checks and native no-replace rename;
- `host/clea_host/infrastructure/windows_staged_database_publisher.py`: production Windows publisher/factory connected to the runner;
- Windows-specific tests in `tests/test_windows_native_path_guard.py`, `tests/test_windows_native_staging.py` and `tests/test_windows_wp02_staged_publisher.py`.

No path-based replacement, copy fallback, cross-volume move, or direct SQLite access to the target database is permitted. The Windows publisher supports local NTFS only.

## 8. Implementation progress — Windows path guard

The first Windows-native implementation slice is now present:
- `host/clea_host/infrastructure/windows_native_path_guard.py`
- `tests/test_windows_native_path_guard.py`
- `.github/workflows/wp02-windows-native-path-guard.yml`

Implemented and exercised on GitHub Actions Windows Server 2022 (x64, local NTFS):
- reject relative, UNC, device/extended-length, directory-only and ambiguous target paths;
- reject non-fixed volumes and non-NTFS filesystems;
- walk parent components one at a time using `CreateFileW(FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OPEN_REPARSE_POINT)`;
- reject reparse-point and non-directory components;
- query and retain the final parent directory HANDLE and its `FILE_ID_INFO` identity;
- declare explicit 64-bit ctypes signatures for the Win32 APIs.

The Windows workflow now executes the full publisher integration. The current passing run is documented in Sections 15–18 below; it includes path validation, ACL checks, staging identity checks, native publication and real WP02 runner integration.

## 9. Non-claims

The Windows Server 2022 / NTFS CI results do not constitute Windows 11 acceptance. No claim is made for ReFS, network filesystems, hostile same-user processes, hostile local administrators, or power-loss durability of the directory-entry rename. The exact SQLite 3.37.0 workflow validates the SQLite/migration contract but is not yet a combined Windows + SQLite 3.37.0 native Publisher run.


## 10. Implementation progress — protected staging slice

The following code has been added after the path-guard slice:

- `host/clea_host/infrastructure/windows_native_staging.py` obtains the current process user SID from the process token.
- It creates a uniquely named staging child directory below the pinned target parent, using a protected DACL with exactly two allow ACEs: SYSTEM and the current user SID.
- It reopens the directory without following reparse points, verifies the DACL is protected from inheritance, checks that the ACE set is exactly the two expected principals with `FILE_ALL_ACCESS`, and checks the volume serial against the pinned target parent.
- It creates `database.sqlite3` with `CREATE_NEW`, applies the same protected DACL, retains the database HANDLE, verifies the DACL and regular-file attributes, and records the volume serial and 128-bit file ID.
- The Windows CI workflow now includes `tests/test_windows_native_staging.py`.

Security boundary: this DACL protects against other Windows principals; it does not protect against a hostile process running as the same user. A failed or ambiguous native operation preserves the staging path for inspection; automatic recursive cleanup is intentionally not attempted by this slice.

**Windows CI evidence:** run `49509125025` completed successfully on Windows Server 2022 x64 / NTFS. The path-guard suite passed 6 tests; the protected-staging suite passed 2 tests, including exact DACL principal/mask verification, same-volume identity, exclusive `CREATE_NEW` behavior, and ambiguous-basename rejection. This verifies the exercised Windows APIs on that runner, not every Windows 11 filesystem/ACL configuration.

**Remaining security and integration gaps:** the module is not integrated with the WP02 publisher factory or SQLite runner. The parent ACL gate and callable staging identity revalidation are now implemented and exercised in Windows CI, but the caller must still invoke `ProtectedStaging.revalidate()` after SQLite closes. Protected cleanup and production runner/lifecycle integration remain outstanding; handle-relative no-replace rename is implemented in the native staging module. This remains an implementation slice, not a production Publisher.


## 11. Implementation progress — parent ACL and identity revalidation

The Windows staging implementation now also:

- Requests `READ_CONTROL` on pinned directory handles so ACL inspection is performed against the retained directory object, not a pathname-only query.
- Walks the target directory chain from the final parent to the drive root and inspects each directory DACL.
- Requires each inspected directory owner to be the current user, SYSTEM, or local Administrators.
- Rejects unsupported ACE types and rejects allow ACEs for untrusted principals when they grant delete, delete-child, WRITE_DAC, WRITE_OWNER, GENERIC_WRITE, or GENERIC_ALL. Deny ACEs do not make a permissive allow ACE acceptable; the check is intentionally conservative.
- Treats the Windows OWNER RIGHTS SID as bounded by the separately verified trusted owner. Local Administrators and SYSTEM remain trusted platform principals; this design does not defend against a hostile local administrator or a hostile process running as the current user.
- Re-resolves the target-parent path and compares its volume/file identity with the retained parent HANDLE before staging creation and during staging revalidation.
- Reopens the staging directory and database path with reparse-point-safe flags, checks directory/file type, verifies the protected DACL again, and compares the reopened identities to the originally retained volume serial + file IDs.
- Exposes `ProtectedStaging.revalidate()` for the future publisher to call after SQLite connections are closed and immediately before publication.

**Windows CI evidence:** run `49510755343` succeeded on Windows Server 2022 x64 / NTFS. The path guard passed 6 tests and the protected-staging suite passed 2 tests. The staging test now exercises the full parent-chain ACL check and `ProtectedStaging.revalidate()`. Its test directory is created below the runner user's profile rather than the shared temporary directory; a permissive shared-temp ACL correctly failed closed during earlier test runs.

**Remaining:** this does not yet make path-based SQLite opens race-free against same-user processes or local administrators. It does not implement handle-relative staging-directory creation via `NtCreateFile`, the complete W01–W22 matrix, or production publisher/lifecycle integration. Windows Server 2022 CI is not a substitute for the required Windows 11 acceptance run.


## 12. Implementation progress — handle-relative no-replace publication

The staging module now provides `publish_no_replace(staging, target_basename)`:

- Revalidates the target-parent chain, staging directory, staging file identity and protected DACL before publication.
- Opens a narrow RootDirectory HANDLE for the validated target parent and compares its file identity to the pinned parent.
- Builds the x64 `FILE_RENAME_INFO_EX` buffer with asserted offsets (`RootDirectory=8`, `FileNameLength=16`, `FileName=20`).
- Calls `NtSetInformationFile` with NT information class 65 and `Flags=0`; there is no replace-existing, path-based, copy, or cross-volume fallback.
- After the rename, reopens the target without following reparse points and verifies regular-file attributes, protected DACL, volume serial and 128-bit file ID against the original staging identity.
- A target collision leaves the original target bytes unchanged and the staging file unpublished.

**Windows CI evidence:** run `49512556874` succeeded on Windows Server 2022 x64 / NTFS. The path-guard suite passed 6 tests; the staging/publication suite passed 4 tests, including successful handle-relative publication, target-collision refusal, DACL/identity revalidation and exclusive `CREATE_NEW` behavior.

**Not yet production-ready:** the native rename slice is not wired into the WP02 runner or publisher factory. Revalidation must be called after SQLite has closed all connections. Staging directory cleanup, interrupted-publication recovery, concurrent-initializer tests, the full W01–W22 suite, and Windows 11 acceptance remain outstanding.

## 13. Implementation progress — production Windows Publisher integration

A concrete production publisher has now been added:

- `host/clea_host/infrastructure/windows_staged_database_publisher.py`
- `WindowsStagedDatabasePublisherFactory` validates the absolute target path, refuses an already-existing target before SQLite is invoked, pins the local-NTFS parent directory, and creates the protected staging database beneath that parent.
- `WindowsStagedDatabasePublisher` implements the platform-neutral publisher protocol. It checks for SQLite sidecars and calls `ProtectedStaging.revalidate()` immediately before native publication.
- Publication delegates only to `publish_no_replace()`, which uses the previously tested handle-relative `NtSetInformationFile(FileRenameInformationEx)` operation with replacement disabled.
- After successful publication and destination identity verification, the publisher closes retained handles and removes the now-empty staging directory. Cleanup failure is surfaced as a post-publication cleanup error; it never rolls back or replaces the published target.
- On ambiguous commit, unexpected builder failure, or publication failure, the lifecycle requests preservation. The publisher leaves the database artifact in place and releases its handles for inspection.
- Verified rollback/empty-state cleanup is restricted to the lifecycle's `NOT_COMMITTED + rollback_verified_empty` path. No recursive cleanup or copy fallback is used.

An end-to-end Windows-only runner test suite was added at `tests/test_windows_wp02_staged_publisher.py`:
- complete six-migration WP02 Fresh Init publishes to the target and removes the empty staging directory;
- an existing target is refused and its bytes remain unchanged;
- a migration failure leaves the target unpublished and preserves the private staging database.

The Windows workflow now runs this integration suite in addition to the path-guard and staging/native-publication tests.

**Verification status:** implementation and workflow wiring have been committed, but the newly triggered Windows Actions run has not yet been inspected. Do not treat the new integration as passed until the Windows job completes successfully. The existing Windows Server 2022 native primitive run remains evidence only for the earlier 6 path-guard + 4 staging/publication tests. Windows 11 acceptance and exact SQLite 3.37.0 remain separate outstanding checks.

### Integration safety notes

- SQLite still receives only `publisher.staging_path`; the target pathname is never passed to the SQLite connection factory.
- The factory's existence check is an early refusal only. The no-replace native rename remains authoritative against a target created after the check.
- The Windows implementation's security boundary remains the documented one: it protects against other principals through DACLs, not hostile processes running as the current user or local administrators.
- This publisher is one-shot. A publisher instance cannot be reused after publish, abort, or preservation.

## 14. Post-integration Windows handle-lifetime correction and exact-runtime evidence

The first real Windows runner integration exposed a file-sharing issue that the primitive-only tests could not detect:

- The initial staging database HANDLE had been opened with `DELETE` access before SQLite opened the staging pathname.
- On the Windows Server 2022 runner, the real SQLite connection then failed with `sqlite3.OperationalError: unable to open database file`.
- The path-guard suite (6 tests), native staging/publication suite (4 tests), existing-target refusal test, and migration-failure preservation test all passed in that run. Only the successful end-to-end SQLite open/publish test exposed the handle-lifetime conflict.

The staging handle contract has been corrected:

1. The retained database identity HANDLE is now opened with `GENERIC_READ | GENERIC_WRITE`, without `DELETE`, while SQLite is building the database.
2. After the runner has closed every SQLite connection, checkpointed WAL, switched to DELETE journal mode, and rejected sidecars, the publisher revalidates the retained file identity and DACL.
3. Only then does `ProtectedStaging.open_for_publication()` acquire a second HANDLE with `DELETE | READ_CONTROL | FILE_READ_ATTRIBUTES`; it verifies that HANDLE against the original volume/file identity and protected DACL, then releases the old identity HANDLE.
4. `NtSetInformationFile(FileRenameInformationEx)` uses this post-SQLite HANDLE.

This is a substantive correctness fix, not a test-only workaround. The end-to-end Windows success case must be rerun before considering B-02.5 verified.

**Exact SQLite evidence:** GitHub Actions run `49512556929` completed successfully. Its job was named “Python 3.10.12 linked to SQLite 3.37.0”; it built SQLite 3.37.0, proved the Python sqlite3 module linked to exactly `(3, 37, 0)`, and passed the complete B-01 suite plus the WP02 file-backed Fresh Init, v1–v6 migration and rollback matrix. This establishes the exact SQLite 3.37.0 runtime gate for that tested commit. It does not establish Windows native Publisher correctness, which remains a separate platform integration gate.

## 15. Windows Server 2022 integration verification

The handle-lifetime correction was exercised by the full Windows workflow on commit `5252713c2b351e56f2cc51dc9989437bfc897836`.

**GitHub Actions run:** [49514589342](https://github.com/junctioner/local_agent/actions/runs/49514589342) — **success**, Windows Server 2022 x64 / NTFS.

Observed test results from the job log:

- Windows native path guard: **6 tests passed**.
- Protected staging and native no-replace publication: **4 tests passed**.
- Real WP02 runner + Windows Publisher integration: **3 tests passed**:
  - existing target refused without modifying its bytes;
  - migration failure leaves target unpublished and preserves the staging database;
  - all six WP02 migrations complete, the database is published at the requested target, and the empty staging directory plus SQLite sidecars are absent.

The previously observed SQLite open failure is resolved by deferring DELETE access until after SQLite closes. The integration workflow installs the pinned `rfc8785==0.1.4` dependency using the repository's hash-pinned requirements file.

**Verified scope:** this establishes the Windows Server 2022 / NTFS implementation path for the tested cases. It does not yet establish Windows 11 acceptance, concurrent-initializer race coverage, power-loss durability, ReFS, or hostile same-user-process resistance. Exact SQLite 3.37.0 is a separate runtime workflow; the current exact-runtime rerun for the newer commit is still running and must be checked independently.

## 16. Concurrent initializer acceptance

The integration suite now includes a two-thread race against the same initially absent target. Both initializers use independent runner instances and independent SQLite connections, synchronized at entry.

**GitHub Actions run:** [49514928552](https://github.com/junctioner/local_agent/actions/runs/49514928552) — **success**, Windows Server 2022 x64 / NTFS.

Results:
- Path guard: 6/6 passed.
- Protected staging and native no-replace publication: 4/4 passed.
- Full WP02 runner integration: 4/4 passed, including the concurrent initializer race.
- The race produced exactly one published database and one refusal; the resulting target passed `PRAGMA integrity_check` and had `user_version=6`. No SQLite sidecars remained.

This validates the no-replace publication boundary for the tested two-initializer race. It does not replace broader stress testing, process-crash injection, or Windows 11 acceptance.

## 17. Exact SQLite 3.37.0 rerun on the integrated runner code

The exact-runtime workflow was rerun after the Windows handle-lifetime correction.

**GitHub Actions run:** [49514529730](https://github.com/junctioner/local_agent/actions/runs/49514529730) — **success**.

The job built SQLite 3.37.0 and CPython 3.10.12, verified that `sqlite3.sqlite_version_info == (3, 37, 0)`, then passed:
- complete B-01 test suite;
- WP02 migration manifest validation;
- file-backed WP02 MigrationRunner tests;
- file-backed whole-database Fresh Init tests;
- full fresh WP02 v1–v6 candidate migration and per-version rollback matrix;
- WP03 Genesis/hash fixed vectors and v0001 target fingerprint checks.

The exact runtime and Windows Server 2022 native integration gates have therefore both passed on the relevant implementation line. The Windows-only integration suite itself uses the Windows runner's Python 3.12 runtime; the exact SQLite workflow separately verifies the SQLite 3.37.0 database/migration contract. A combined Windows + SQLite 3.37.0 native Publisher run has not yet been performed.

## 18. W01–W22 acceptance status after expanded Windows CI

**Current Windows run:** [49518135463](https://github.com/junctioner/local_agent/actions/runs/49518135463) — success, Windows Server 2022 x64 / NTFS. The job ran 13 path tests, 12 staging/native-publication tests and 9 real WP02 Publisher integration tests (34 total).

| ID | Coverage in current implementation | Status |
|---|---|---|
| W01 | Existing target database is refused before SQLite initialization | **PASS** |
| W02 | Existing zero-byte target is refused and remains zero-byte | **PASS** |
| W03 | Existing target directory is refused; contents remain unchanged | **PASS** |
| W04 | Full runner test creates a competing target after factory precheck and immediately before native no-replace rename | **PASS** |
| W05 | Junction parent component rejected using a real NTFS junction | **PASS** |
| W06 | Symlink parent component rejection | **PASS** |
| W07 | Staging directory re-resolution to a different file identity is rejected | **PASS — deterministic identity substitution test** |
| W08 | Staging database path replaced by a different file identity is rejected | **PASS** |
| W09 | Successful build has no sidecars; injected leftover WAL sidecar blocks publication and staging is preserved | **PASS** |
| W10 | Ambiguous COMMIT outcome preserves staging in the platform-neutral lifecycle tests | **PASS — lifecycle gate** |
| W11 | Full runner reaches committed state, injected target collision makes native rename fail, and committed staging remains preserved | **PASS** |
| W12 | Two simultaneous initializers: exactly one publishes; resulting DB integrity and version verified | **PASS** |
| W13 | Staging database path replaced with a symlink to an external file is rejected during revalidation | **PASS** |
| W14 | Deterministic volume probe proves non-NTFS and remote drive types fail closed | **PASS — test seam** |
| W15 | Unicode destination publication passes; overlong component and MAX_PATH paths are explicitly refused | **PASS** |
| W16 | Parent DACL granting untrusted Everyone FILE_DELETE_CHILD is rejected | **PASS** |
| W17 | Injected staging volume-identity mismatch is rejected before SQLite initialization/publication | **PASS — deterministic identity seam** |
| W18 | Same-volume protected staging and handle-relative no-replace rename succeed on NTFS | **PASS** |
| W19 | Destination collision preserves original target bytes and staging file | **PASS** |
| W20 | UNC/device/network-style paths are refused lexically before native publication | **PASS — path gate** |
| W21 | x64 FILE_RENAME_INFO_EX offsets are asserted in the native publish path; Unicode publication exercises UTF-16 filename handling | **PASS** |
| W22 | Child process terminated at pre-COMMIT, post-COMMIT/pre-checkpoint, post-checkpoint/pre-rename and post-rename/pre-cleanup; each resulting state is inspected | **PASS — process-crash gate**; physical power loss remains untested |

### Remaining acceptance work

1. Execute the acceptance suite on Windows 11 x64 / NTFS before marking the platform profile accepted.
2. Perform a separate physical power-loss/durability experiment if the product requires a claim about directory-entry persistence. The process-termination tests below do not prove power-loss durability.
## 19. Expanded W13/W14 validation

The Windows workflow was expanded again after Section 18:

- W13: the staging database pathname is replaced with a symlink to an external file after staging creation; `ProtectedStaging.revalidate()` rejects the reparse-point substitution.
- W14: local-volume validation was factored into a deterministic probe seam. Tests verify both a fixed exFAT volume and a remote drive type are rejected before publication.

**GitHub Actions run:** [49518135463](https://github.com/junctioner/local_agent/actions/runs/49518135463) — success, Windows Server 2022 x64 / NTFS.

Final counts: 13 path tests + 12 staging/native-publication tests + 9 full WP02 Publisher integration tests = **34 passing tests**. The current Windows test line covers W01–W22 process-crash behavior. Windows 11 acceptance and physical power-loss durability remain open.

The exact SQLite 3.37.0 runtime workflow was triggered again for the expanded crash-test code line; run `49518135270` is still in progress. The previous exact-runtime run `49514529730` remains a completed passing result for the WP02 v1–v6 Fresh Init and rollback matrix.
## 20. W22 process-crash boundary validation

The Windows runner integration now starts a separate child process for each crash point and terminates it with `os._exit`, deliberately bypassing Python cleanup:

- after the first migration SQL executes but before COMMIT;
- after COMMIT returns but before WAL checkpoint/finalization;
- after WAL checkpoint/DELETE journal finalization but before native rename;
- immediately after native no-replace rename succeeds but before Publisher cleanup.

The parent test process verifies the observed target/staging state after each abrupt process termination. Before rename, the target remains absent and the staging database remains available. After rename, the target exists, passes `PRAGMA integrity_check`, and has `user_version=6`; the now-empty staging directory remains as expected because cleanup was interrupted.

**GitHub Actions run:** [49518135463](https://github.com/junctioner/local_agent/actions/runs/49518135463) — success. The WP02 Windows integration suite now contains 9 tests, including all four crash points.

This is process-crash evidence only. It does not simulate sudden power removal, storage-controller cache loss, filesystem metadata loss, or guarantee directory-entry durability.
## 21. Windows 11 local acceptance handoff

Because GitHub-hosted Windows Server runners are not a Windows 11 client environment, a local acceptance runner and concise runbook have been committed:

- `scripts/windows/run_wp02_windows11_acceptance.ps1`
- `docs/design/wp02/windows11-native-publisher-acceptance-runbook.md`

The script verifies Windows 11 client x64, local fixed NTFS storage, Python 3.12 and SQLite >= 3.37.0; installs the hash-pinned canonicalization dependency; then runs the three Windows Publisher test suites. It writes a timestamped transcript under `artifacts/windows11-acceptance/` and does not persistently change PowerShell execution policy.

**Execution status:** not yet run on the user's Windows 11 machine. The hosted Windows Server 2022 result must not be substituted for this local acceptance.

## 22. Physical power-loss validation plan

A controlled destructive lab protocol has been specified in:

- `docs/design/wp02/windows-power-loss-durability-validation-plan.md`

The plan separates seven checkpoints: before database work, during migration, after COMMIT/before checkpoint, after finalization/before rename, across the rename call, after rename success/before cleanup, and after cleanup. It requires a sacrificial isolated DUT, independent power controller and off-device evidence, post-boot SQLite/schema validation, and at least 30 iterations per scenario.

**Status: DESIGN READY FOR CONTROLLED LAB EXECUTION; PHYSICAL POWER-LOSS TRIALS NOT RUN.**

The current W22 process-crash suite remains distinct evidence. Neither successful process termination tests nor a successful live rename establish power-loss durability of the NTFS directory entry. Until the physical experiment is completed, the directory-entry durability guarantee remains **NOT ESTABLISHED**. The plan explicitly prohibits using a developer's primary workstation or production data for destructive trials.

