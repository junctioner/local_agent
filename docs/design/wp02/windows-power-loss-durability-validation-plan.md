# WP02 Windows Native Publisher — Physical Power-Loss Durability Validation Plan

- Status: **DESIGN READY FOR CONTROLLED LAB EXECUTION**
- Scope: empirical durability characterization of the Windows native staged publisher on local fixed NTFS storage.
- Related design: `docs/design/wp02/windows-native-publisher-design.md`
- Implementation under test: `WindowsStagedDatabasePublisherFactory`, `WP02SQLiteFreshInitRunner`
- Safety classification: destructive infrastructure test; **never run on a developer workstation containing valuable data or on a production database**.

## 1. Purpose and non-claims

The existing W22 tests terminate a process at four boundaries. They do not remove power, reset a storage controller, discard volatile device caches, or validate post-power-loss NTFS metadata recovery.

This plan defines a controlled experiment to observe whether a completed WP02 Fresh Init is recoverable across abrupt physical power loss. It does not assume that:
- `FlushFileBuffers(database_handle)` makes a later directory-entry rename power-loss durable;
- NTFS atomic rename implies durable rename metadata after sudden power loss;
- a successful return from `NtSetInformationFile(FileRenameInformationEx)` proves the directory update reached non-volatile media;
- one tested PC, SSD, firmware, Windows build, or storage policy represents all supported Windows systems.

A passing experiment is evidence only for the exact recorded hardware, firmware, OS, filesystem, driver, cache configuration, and test procedure.

## 2. Safety prerequisites — hard stop conditions

Do not start until all conditions below are met:

1. Use a dedicated sacrificial Windows test machine or a disposable VM only if the experiment is explicitly scoped to the VM's virtual storage stack. A VM result is not physical-device power-loss evidence.
2. Use a dedicated test volume or disk containing no user data, no OS boot volume, and no unrelated application data.
3. The test target database path must be newly created for each iteration. Never point the runner at an existing user database.
4. Preserve a recoverable test-machine image and a separate copy of all required test scripts and logs on another machine/device.
5. Confirm that a forced power cut cannot affect other machines, shared storage, network devices, or users.
6. Use a remotely controlled PDU / hardware power-cut controller with an independent controller/logging path. Do not ask an operator to pull a cable during an uncontrolled timing window.
7. Verify that the power controller can cut power to the DUT only, and that the test operator can safely restore power.
8. Record whether the storage device has volatile write cache, power-loss protection (PLP), battery-backed cache, and whether write-cache settings are enabled. Do not silently change them between test cases.
9. Keep `execution_enabled=false`, all Executors disabled, and Production Credential Issuer disabled. The experiment tests database initialization only.
10. If the DUT cannot be isolated or the storage cache state cannot be recorded, stop and mark the experiment **NOT RUN**.

No ACL weakening, security policy relaxation, or production credential creation is part of this experiment.

## 3. Test fixture and observability

### 3.1 Required fixture

- Exact DUT model, CPU, motherboard, BIOS/UEFI version.
- Storage device model, firmware, interface, controller, driver and firmware versions.
- Windows edition, build and UBR.
- NTFS volume identity, allocation unit size, volume configuration and free space.
- Python version, `sqlite3.sqlite_version`, project commit SHA and migration manifest checksum.
- Publisher test binary/script commit SHA.
- PDU/controller model, firmware, command timestamp source and measured cut latency.
- Storage cache policy and PLP status from device/vendor documentation or controller telemetry.

### 3.2 Per-iteration evidence

Persist evidence outside the DUT volume:
- iteration UUID and scenario;
- monotonic and wall-clock timestamps for each checkpoint;
- child process PID and exit state;
- controller cut command and power-off acknowledgement timestamps;
- power-restoration timestamp;
- DUT boot/recovery result;
- target and staging path inventory;
- file sizes and SHA-256 hashes where readable;
- SQLite `PRAGMA integrity_check`, `PRAGMA user_version`, `PRAGMA journal_mode`;
- presence of `-wal`, `-shm`, and `-journal` sidecars;
- migration ledger versions/checksums and expected schema fingerprint;
- complete stdout/stderr and Windows event/recovery logs relevant to the volume.

Do not rely on logs stored only on the volume being power-cut.

## 4. Required checkpoints

The harness must expose externally observable checkpoints. The checkpoint signal must be emitted to the independent controller before the controller issues the power cut.

| ID | Checkpoint | Expected state immediately before power cut |
|---|---|---|
| P01 | Staging database created, before migrations | Target absent; private staging exists |
| P02 | Migration transaction active, before COMMIT | Target absent; staging may contain uncommitted work |
| P03 | COMMIT returned, before WAL checkpoint/finalization | Target absent; staging database exists; WAL may exist |
| P04 | WAL checkpoint completed, DELETE journal selected, connections closed, sidecars absent, before rename | Target absent; finalized staging database exists |
| P05 | Native no-replace rename call issued, before return is observed | Rename outcome intentionally uncertain |
| P06 | Native no-replace rename returned success, before Publisher cleanup | Target expected present; staging directory may be empty |
| P07 | Publisher cleanup completed | Target expected present; staging directory removed |

P05 is inherently timing-sensitive: the external controller may cut power before, during, or after the filesystem operation. Record the controller's actual timing uncertainty; do not label an iteration as an exact sub-window unless independently measured.

## 5. Execution matrix

Run each scenario with fresh target/staging paths. Start with a small pilot, then repeat each accepted case at least 30 times. Increase repetitions if any result is ambiguous or inconsistent.

| Scenario | Checkpoint | Purpose |
|---|---|---|
| L01 | P01 | Recovery from power loss before database work |
| L02 | P02 | Recovery from interrupted migration transaction |
| L03 | P03 | Recovery after COMMIT but before WAL finalization |
| L04 | P04 | Recovery after staging database finalization but before publication |
| L05 | P05 | Empirical outcome when power is cut across the rename operation |
| L06 | P06 | Recovery after rename reports success but before cleanup |
| L07 | P07 | Baseline: completed initialization survives a controlled power cycle |

For every scenario:
1. Re-image/reset the disposable test fixture to a known baseline when necessary.
2. Generate a unique target path and iteration UUID.
3. Start the real WP02 Fresh Init runner using the production Windows publisher implementation.
4. Wait for the externally observable checkpoint signal.
5. Have the independent controller cut DUT power and record command/acknowledgement timing.
6. Restore power only after the controller confirms the DUT is fully off.
7. Boot Windows and allow filesystem recovery to complete. Do not run repair utilities before collecting initial evidence.
8. Collect volume and file evidence read-only before attempting any application-level recovery.
9. Run the validation procedure in Section 6.
10. Archive all evidence off-device and reset to the baseline before the next iteration.

Do not simulate a physical power cut by killing the Python process; that is already covered by W22 and is a different failure model.

## 6. Post-boot validation and classification

For each iteration, inventory target and staging before opening either database with SQLite.

### 6.1 Allowed terminal states

**State A — pre-publication, recoverable staging**
- Target is absent.
- Exactly one expected staging database is present.
- Staging database opens read-only.
- `PRAGMA integrity_check` returns `ok`.
- `PRAGMA user_version` and migration ledger agree with the checkpoint's expected commit state.
- No unexpected sidecars remain, or any remaining sidecar is handled only by a separately documented SQLite recovery procedure on a forensic copy.

**State B — published, valid target**
- Target exists and is a regular file.
- Target passes `PRAGMA integrity_check`.
- `PRAGMA user_version` equals the expected final version (currently 6).
- Migration ledger and schema fingerprint match the candidate manifest.
- No unexpected SQLite sidecars remain.
- Staging directory state is consistent with whether cleanup had completed.

**State C — no database work started**
- Target is absent.
- Staging is absent or contains only a known empty fixture directory.
- No partial target is present.

### 6.2 Failure / ambiguous states

Any of the following is a failed iteration requiring investigation:
- target exists but fails integrity or migration-ledger checks;
- target is truncated, zero length, or partially populated;
- both target and staging contain conflicting databases;
- neither target nor staging exists after a checkpoint where one should be recoverable;
- unexpected journal/sidecar state cannot be safely reconciled;
- NTFS reports volume errors or requires repair;
- the observed state cannot be mapped to State A, B, or C with evidence.

Never auto-delete or overwrite an ambiguous artifact. Preserve a forensic image/copy and record the iteration as **FAIL / AMBIGUOUS**, not PASS.

## 7. Acceptance criteria

A scenario is **EMPIRICALLY PASSING** only when every iteration lands in an allowed terminal state appropriate to its checkpoint, with no integrity, migration, filesystem, or evidence failures.

The overall experiment is **COMPLETE — NO FAILURE OBSERVED** only when:
- every required scenario L01–L07 has at least 30 valid iterations;
- all iterations have complete independent power-controller timing evidence;
- no iteration enters a failed/ambiguous state;
- the exact environment and cache configuration are fully recorded;
- a second reviewer can reproduce the classification from archived evidence.

This result must not be worded as a universal durability guarantee. Use this exact bounded claim:

> Under the recorded hardware, firmware, Windows build, NTFS configuration, storage cache policy, and test procedure, the specified number of abrupt power-loss trials produced no observed database-integrity or publication-state failure.

Any failure blocks a durability claim and requires root-cause analysis and a revised implementation or narrower support statement.

## 8. Implementation implications and open technical questions

1. The current publisher flushes the database file where supported, but does not establish that the parent directory rename metadata is durable on non-volatile media.
2. A successful native rename and subsequent destination identity verification establish an observed namespace transition while the OS is running; they do not prove persistence across immediate power removal.
3. Investigate whether a documented Windows-supported mechanism exists for the required directory metadata durability guarantee on the target OS/filesystem/device profile. Do not invent a directory-handle flush contract or assume that opening a directory and calling `FlushFileBuffers` is supported.
4. Evaluate storage-device PLP and write-cache configuration as part of the supported deployment profile, not as an undocumented assumption.
5. If a contractual guarantee cannot be established, retain the fail-closed publication design and explicitly state that power-loss durability is empirically characterized but not guaranteed.
6. The experiment does not validate hostile same-user processes, hostile administrators, network filesystems, ReFS, or cross-volume publication.

## 9. Current evidence versus planned evidence

| Evidence | Status |
|---|---|
| Windows Server 2022 / NTFS W01–W22 process-crash suite | PASS (GitHub Actions evidence) |
| Windows 10 Enterprise 22H2 / local NTFS publisher suite | PASS (user-reported exploratory run) |
| Exact SQLite 3.37.0 migration/runtime workflow | PASS (separate GitHub Actions gate) |
| Physical power-loss trials L01–L07 | **NOT RUN** |
| Post-power-loss directory-entry durability guarantee | **NOT ESTABLISHED** |
| Windows 11 client native publisher acceptance | **NOT RUN** |

## 10. Exit rule

Until L01–L07 are executed on an isolated sacrificial hardware fixture and the evidence is reviewed:
- keep the Windows native publisher's power-loss durability claim **OPEN / NOT PROVEN**;
- do not promote process-crash tests as physical power-loss evidence;
- do not use production data or a developer's primary workstation for destructive testing;
- keep all real Executors and production credential issuance disabled.
