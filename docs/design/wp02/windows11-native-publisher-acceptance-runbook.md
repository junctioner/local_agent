# WP02 Windows 11 Native Publisher Acceptance Runbook

## Purpose

The Windows Server 2022 / NTFS hosted CI suite currently passes 34 tests, including the W01–W22 contract and four process-crash boundaries. The supported deployment profile is Windows 11 x64 / local NTFS, so a local Windows 11 run is still required before claiming that profile is accepted.

This runbook is for the existing Windows 11 x64 development machine. It does not change system-wide execution policy, install services, or require Docker/WSL.

## Preconditions

- Windows 11 x64 client edition (Enterprise/Pro/Home).
- Repository checkout on a local fixed NTFS volume, not a network share.
- Git checkout on branch `design/clea-v1-b01-ddl`, including the current Publisher code and tests.
- Python 3.12 available through the Windows `py` launcher.
- Network access for the hash-pinned `rfc8785==0.1.4` wheel if it is not already cached.

## Run

Open PowerShell in the repository checkout and execute:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\windows\run_wp02_windows11_acceptance.ps1
```

The execution-policy override applies only to this PowerShell process. The script does not call `Set-ExecutionPolicy` and does not persist a policy change.

The script verifies:
- Windows 11 client OS and 64-bit architecture;
- the repository volume is a local fixed NTFS volume;
- Python 3.12 and the linked SQLite runtime meet the WP02 minimum;
- the canonicalization dependency installs using the repository's hash-pinned requirements;
- all three Windows Publisher suites run successfully:
  - path guard;
  - protected staging/native publication;
  - full WP02 runner integration, including concurrency, target races, sidecars and process-crash boundaries.

## If the available machine is Windows 10

The separate exploratory runner is available for Windows 10 client builds 19041 and later:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\windows\run_wp02_windows10_exploratory.ps1
```

Its transcript is written under `artifacts/windows10-exploratory/`. This run is useful for detecting Windows 10 compatibility regressions on the current machine, but it is explicitly **not Windows 11 acceptance** and does not relax the Windows 11 build gate above.

## Evidence output

The script writes a timestamped PowerShell transcript under:

`artifacts/windows11-acceptance/wp02-windows11-YYYYMMDD-HHMMSS.log`

Keep the transcript unchanged. If a test fails, preserve the complete transcript and any remaining `.clea-staging-*` directories; do not manually delete ambiguous staging databases until the failure has been diagnosed.

## Acceptance interpretation

- A successful run proves the exercised code/tests on that particular Windows 11 machine and its local NTFS volume.
- A failed run is a real acceptance failure or environment incompatibility; retain the exact failing output.
- This is not a power-loss durability test. Process-crash coverage does not prove filesystem metadata persistence after sudden power removal.
- It does not extend support to ReFS, SMB/UNC, network drives, hostile same-user processes, or hostile local administrators.

## Current status

- Windows Server 2022 / NTFS hosted CI: 34 tests passed (GitHub Actions run 49518135463).
- Exact SQLite 3.37.0 runtime: passed on run [49525228310](https://github.com/junctioner/local_agent/actions/runs/49525228310), including 301 B-01 tests and 92 WP02 tests; the fresh-only v1–v6 success and per-version rollback cases passed.
- Exact-runtime staged lifecycle follow-up: run [49526209219](https://github.com/junctioner/local_agent/actions/runs/49526209219) passed; the staged Fresh Init lifecycle suite is now an explicit successful workflow step.
- Windows 11 local acceptance: **awaiting execution on a Windows 11 client**.
- Windows 10 exploratory runner: available separately; results must not be reported as Windows 11 acceptance.
