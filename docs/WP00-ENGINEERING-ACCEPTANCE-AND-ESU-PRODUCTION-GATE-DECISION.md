# WP00 Engineering Acceptance and ESU Production Gate Decision

- Decision date: 2026-12-11
- Repository: `junctioner/local_agent`
- Status: USER-APPROVED
- Scope: WP00 E1 engineering acceptance versus future production security qualification

## 1. User decision

The user directed CLEA to continue engineering acceptance now and treat ESU verification as an independent security gate before production use.

## 2. Engineering acceptance

WP00 E1 may proceed without first proving ESU enrollment or current Windows security-update coverage. ESU status may remain `UNKNOWN` during engineering acceptance.

WP00 E1 engineering evidence remains required:
- Confirm the approved local target facts: Windows 10 Enterprise 22H2 x64, observed WindowsVersion 2009 and OS Build 19045.
- Record exact Git, Node.js, Python, and Firefox versions.
- Validate the project Python 3.12 baseline without changing `.python-version`; the user's temporary Python 3.10 diagnostic choice remains unchanged.
- Run required Python compile and unit tests, JavaScript checks/tests, extension build/package checks, and Windows 10 local smoke tests.
- Preserve required Windows Server 2022 CI checks.
- Record commands, exit codes, test counts, build commit SHA, and security invariant assertions.
- Keep all runtime execution capabilities disabled.

ESU/LTSC servicing status is not a WP00 E1 engineering closure prerequisite. This does not imply that the operating system is currently receiving security updates.

## 3. Independent production security gate

Before any future real Executor is approved for production use on this machine, a separate security review must establish that the OS is under valid, applicable security maintenance, such as active ESU coverage or an applicable supported LTSC lifecycle.

The review must use authoritative evidence for the actual edition/channel and enrollment or servicing status. Windows edition name, OS build, installed update history, Windows Update service state, or a licensing status for the base Windows product alone is insufficient to prove ESU coverage.

If valid security-maintenance coverage cannot be established, production execution on this machine remains prohibited. This production gate is independent of WP00 engineering acceptance and remains mandatory even if WP00 E1 closes.

## 4. Unchanged project baselines

- Local engineering and native acceptance target: Windows 10 Enterprise 22H2 x64.
- CI Windows runner: Windows Server 2022.
- Project Python baseline: Python 3.12; `.python-version` unchanged.
- Node.js baseline unchanged.
- Python 3.10 remains a temporary local diagnostic environment only.
- WP01 E1 remains gated by WP00 E1 engineering closure.

## 5. Unchanged safety invariants

- `execution_enabled=false`
- `git_status_executor_v1.enabled=false`
- All Executors disabled.
- Production Credential Issuer Disabled.
- No production Token, Attempt, or Idempotency is created.
- No Native Host or Git Runtime installation is authorized by this decision.
- No Registry, ACL, or DPAPI changes are authorized.
- No process launch, shell task, automatic confirmation, or automatic send.

Completing WP00 E1 engineering acceptance does not enable any Executor or satisfy the independent production security gate.

## 6. Decision outcome

**Engineering work continues:** ESU verification must not block WP00 E1 engineering validation.

**Production remains gated:** valid OS security-maintenance coverage is a mandatory independent prerequisite before any real Executor production approval.

**Current state:** WP00 E1 remains BLOCKED / NOT CLOSED until its engineering evidence is complete; ESU status remains UNKNOWN and is tracked separately.
