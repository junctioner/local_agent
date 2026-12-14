# WP01 PR01 — C05-F29 D05.2 Original Migration Evidence Acquisition Register

- Status: **EVIDENCE REQUEST REGISTER ESTABLISHED — ORIGINAL RUNNER / ARTIFACTS / DEPLOYMENT FACTS NOT RECEIVED**
- Date: 2026-12-14
- Repository: `junctioner/local_agent`
- Working branch: `design/wp01-pr01-readiness-closure`
- Baseline before this record: `082b043770fd66833edaadd72222148df610f1d7`
- Evidence owner: `bjw / junctioner` (single project owner; no additional approval chain)
- Scope: D05.2 evidence acquisition only. No implementation authorization is created.

## 1. Purpose and disposition

F24/F27 establish the intended C1 lineage, compatibility-fence and physical-transition design. F25/F28 establish the current repository source/path inventory. They do not prove how the original v1-v6 runner behaved, whether a published runner can bypass a future C1 fence, or what databases/artifacts exist outside the currently visible repository.

This register defines the minimum evidence needed to resolve those facts. An item not supplied or not independently verifiable remains **NOT RECEIVED / UNKNOWN**. A missing artifact is not permission to reconstruct presumed historical behavior.

## 2. Additional repository-side evidence obtained for D05.2

### 2.1 Tag refs

- Queried GitHub Git matching refs endpoint for `refs/tags/`.
- Result: zero matching tag refs returned.
- This is evidence about the currently visible Git tag refs at query time. It does not prove that tags were never created, deleted, moved, or mirrored elsewhere.
- The separate `/tags?per_page=100` endpoint was rejected by the connector allowlist; it was not used as evidence.

### 2.2 Actions workflow-run history

- Queried repository Actions workflow runs with pagination.
- GitHub reported `total_count=655`; seven pages contained 100, 100, 100, 100, 100, 100 and 55 runs.
- All returned runs referenced workflow ID `446779395`, path `.github/workflows/node-tests.yml`.
- Observed run events were `push` and `pull_request`.
- The run history spans the repository's currently returned history from 2026-12-09 through 2026-12-13.
- The existence of successful Node test workflow runs is not evidence that SQLite migration tests ran; no migration implementation/test path was found in the inspected historical commit tree below.

### 2.3 Historical SQLite design branch locator

A historical Actions run was found for branch `design/m2.10.7-sqlite-migration-manager`:

- Run number: `262`
- Run ID: `48528161740`
- Head commit: `31f075226564081d313b1654b9fc3c8243e929bd`
- Result: workflow conclusion `success`
- The exact commit is retrievable even though the branch is not among the current branch inventory.
- Its complete recursive tree returned `truncated=false`, 124 entries. Relevant paths included the two SQLite design documents `docs/M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md` and `docs/M2.10.7-WP02-SQLITE-CONNECTION-MIGRATION-AND-V6-DESIGN.md`, but no MigrationRunner module, migration registry/manifest implementation, v0001-v0006 executable migration modules, or SQLite migration-test file path.
- The commit diff is a documentation change to migration/startup wording; it does not supply executable runner behavior.

This strengthens the conclusion that the historical branch's visible source tree was design-only. It does not prove no implementation existed in an untracked local workspace, private artifact, deleted branch, external distribution or deployment.

### 2.4 Historical workflow artifacts

- Repository-wide current Actions artifact listing returned `total_count=0`.
- Per-run artifact listing was also checked for the historical SQLite design branch run #262 and the earliest five observed repository runs (#1–#5): each returned zero artifacts.
- This is a sample, not an exhaustive per-run artifact audit across all 655 workflow runs. Therefore the correct conclusion is **no artifacts found in the repository-wide current listing or the sampled runs**, not “no historical artifact ever existed”.
- GitHub Releases listing returned zero current releases.
- No evidence of external package/distribution locations was available.

### 2.5 Commit history

- The commits endpoint returned 100 records for page 1 and 100 for page 2.
- These pages are a partial history view, not a complete proof of repository history. Commit ancestry, unreachable objects, deleted refs and external mirrors remain outside this evidence set.

## 3. Evidence acquisition register

| ID | Evidence required | Minimum acceptable material | Verification method | Current status | If unavailable |
|---|---|---|---|---|---|
| E-01 | Original migration source v1-v6 | Exact source files as shipped/applied, preserving paths and bytes | SHA-256 each file; compare to original commit/tag/build manifest; inspect exact diffs | NOT RECEIVED | Mark original artifact bytes unavailable; do not recreate |
| E-02 | Original Migration Runner | Exact runner source and dependency/entrypoint context | Identify runner version, invocation path, transaction scope, error/rollback handling; bind to commit/build SHA | NOT RECEIVED | Old-runner behavior remains UNKNOWN; no C1 fence safety claim |
| E-03 | Migration checksums and ledger semantics | Per-version expected checksum algorithm/input bytes, ledger schema and sample ledger records | Independently recompute checksums; compare runner logic and recorded values | NOT RECEIVED | No migration checksum or ledger compatibility assumption |
| E-04 | Original-v2 transaction atomicity | Original v2 code plus reproducible transaction boundary evidence (tests/logs or controlled source-level proof) | Verify DDL + ledger + user_version atomicity, crash/rollback behavior and partial-commit handling | NOT RECEIVED | Atomicity NOT PROVEN; no C1 bootstrap against affected lineage |
| E-05 | Old-runner fence bypass/drop resistance | Original runner source and exact C1 guard DDL/trigger plan, once available | Adversarially inspect all DDL paths, trigger drop/disable paths, transaction boundaries and legacy runner invocation | NOT RECEIVED | Fence resistance NOT PROVEN; migration remains blocked |
| E-06 | Historical tags/releases/build identity | Tag names + object SHAs, release assets, build manifests, CI run IDs, artifact digests | Verify refs point to exact commits; verify asset checksums and provenance | PARTIAL: current tag refs zero; current releases zero; 655 Actions runs discovered; sampled run artifacts zero | Historical publication remains UNKNOWN |
| E-07 | Historical workflow artifacts | Relevant run IDs and exact ZIPs/assets, including any non-Actions build outputs | Download exact artifact; inventory files; hash files; bind to run/commit/workflow | PARTIAL: no current repo-wide artifacts; run #262 and runs #1–#5 had none | Do not treat CI success as artifact evidence |
| E-08 | External distribution locations | Installer/package archives, release mirrors, attached files, object-store paths or delivery records | Hash exact bytes; establish origin, date, version and distribution chain | NOT RECEIVED | External distribution UNKNOWN |
| E-09 | Deployed database population | Per database: owner/environment, schema ledger, user_version, table inventory, file identity, backup provenance and source disposition | Read-only inventory against a verified consistent backup; classify P0-P7 using F12/F13; no in-place migration | NOT RECEIVED | All unobserved databases remain UNKNOWN; no rollout/migration |
| E-10 | Backup/recovery evidence for any deployed DB | Consistent SQLite backup including WAL state, digest, restore rehearsal and post-restore integrity output | Verify backup chain, restore to isolated copy, integrity/schema/lineage checks | NOT RECEIVED | No migration/import/restore authorization |

## 4. Evidence packaging format

For each supplied item, preserve the original bytes and include a small manifest with:

1. Evidence ID (E-01 through E-10).
2. Original filename/path and source system.
3. Source commit SHA, tag, workflow run ID, release ID or deployment identifier, where applicable.
4. Acquisition date and acquisition method.
5. SHA-256 digest of every supplied file.
6. Claimed version and the evidence that binds it to that version.
7. Whether the material is original, copied, reconstructed, redacted or derived.
8. Any missing files, truncation, conversion or uncertainty.

Do not convert source code to screenshots or paste snippets as the only evidence. If a screenshot/log is supplemental, retain the machine-readable original as well. Do not include secrets, access tokens, production credentials, private keys or unredacted personal data.

## 5. Minimal acquisition sequence

1. Search the original development workspace, local Git object database, backups and any historical clone for original v1-v6 source and runner.
2. If found, export the exact Git commit/tag or source archive without rewriting files; compute SHA-256 and provide the manifest.
3. Search build output folders, CI downloads, release attachments and any distribution/mirror location for historical packages. Bind each package to a commit/build identity.
4. If a database exists, do not open it for migration or modify it. First produce a consistent read-only inventory/backup package with lineage and provenance; classify each database separately.
5. If no original artifact is found after a bounded search, record the search locations and date as an acquisition result. Keep the technical behavior UNKNOWN rather than manufacturing a replacement history.

## 6. Decision rules

- A design document is not implementation evidence.
- A successful Node CI run is not proof that SQLite migration code or migration tests ran.
- A current empty release/artifact listing is not proof that historical or external distribution never occurred.
- A zero current tag-ref result is not proof that tags were never created or deleted.
- A reconstructed runner may be a future implementation, but cannot serve as evidence of the original runner.
- A fresh test database cannot establish the population or safety of deployed databases.
- Do not execute C1 DDL, bootstrap, legacy import, migration, backup/restore against a live database, or enable Host/Executor behavior under this register.

## 7. D05 exit criteria and current result

D05 may be considered complete for migration implementation readiness only when:

1. E-01 through E-05 are supplied and verified, or a formally chosen forward-only replacement strategy explicitly abandons compatibility with the unavailable historical runner and defines its supported starting population;
2. the C1 fence is shown to resist all relevant old-runner paths, or the old runner is technically excluded from every C1 database path;
3. E-06 through E-10 are resolved for every intended deployment population before any rollout claim;
4. exact DDL, manifest framing, migration ordering, transaction boundaries and recovery behavior are frozen against the verified evidence.

**Current result:** D05 remains PARTIAL. The repository-side locator audit is materially stronger, but original runner atomicity, fence-bypass resistance, historical/external artifact provenance and deployed database populations remain UNKNOWN. C1 migration is NOT IMPLEMENTATION-READY and NOT SAFE TO EXECUTE on the available evidence.

## 8. Non-authorization

This record authorizes evidence collection and read-only inspection only. It does not authorize runtime code changes, DDL, migrations, live database access, backup/restore operations, test execution, PR merge, branch changes, Executor activation or production credential issuance.
