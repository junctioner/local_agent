# CLEA Windows Platform Baseline Decision

- Decision ID: WP00-PLATFORM-BASELINE-01
- Date: 2026-12-10
- Repository: `junctioner/local_agent`
- Status: USER-APPROVED / IMPLEMENTATION AND ACCEPTANCE GATES OPEN
- Supersedes: Windows 11 local-machine requirement stated in earlier WP00 E1 acceptance wording
- Related record: `docs/WP00-E1-ENVIRONMENT-CORRECTION-AND-ACCEPTANCE-SCOPE.md`

## 1. Decision

The user confirmed that there is no plan to upgrade the current computer and approved changing CLEA's local Windows engineering target.

The project baseline is:

| Area | Decision |
|---|---|
| Local development and native acceptance target | Windows 10 Enterprise 22H2 x64 |
| Current observed machine | Windows 10 Enterprise, WindowsVersion 2009, OS Build 19045 |
| Firefox on observed machine | 162.0 (user-reported executable ProductVersion and FileVersion) |
| CI Windows runner | Windows Server 2022; unchanged |
| Node.js baseline | Unchanged; CI baseline remains authoritative |
| Python baseline | Python 3.12; `.python-version` remains 3.12 |
| Python 3.10 | Temporary local diagnostic/runtime environment only, per the user's earlier choice; not a replacement project baseline |
| Windows 11 | Not required for this user's local WP00 E1 acceptance; no Windows 11 support claim is made by this decision |

This is an engineering compatibility and acceptance-target decision. It does not by itself certify every Windows 10 installation, authorize production deployment, or approve any executor.

## 2. Windows servicing and security qualification

Microsoft lists Windows 10 version 22H2 / build 19045 in the General Availability Channel as having reached end of updates on 2025-10-14. Windows 10 Enterprise and Education on the Modern Lifecycle Policy also reached retirement on 2025-10-14. Existing LTSC releases have separate lifecycle dates; ESU is a separate enrollment program and must not be assumed.

References:
- Microsoft Lifecycle, Windows 10 Enterprise and Education: https://learn.microsoft.com/en-us/lifecycle/products/windows-10-enterprise-and-education
- Microsoft Windows 10 end-of-support announcement: https://learn.microsoft.com/en-us/lifecycle/announcements/windows-10-end-of-support
- Microsoft Windows 10 release information: https://learn.microsoft.com/en-us/windows/release-health/release-information

Consequences:

1. Build 19045 alone does not establish that the device is enrolled in ESU or belongs to an LTSC servicing channel.
2. The exact edition/channel and current security-update status must be recorded before any security-sensitive deployment decision.
3. For a standard Windows 10 Enterprise 22H2 installation, the relevant ESU enrollment and update evidence must be verified; do not infer enrollment from the word "Enterprise".
4. This project may continue documentation, development, and compatibility testing on the approved machine. This decision does not waive security controls or turn an out-of-support OS into a supported production environment.
5. If the OS is neither covered by a valid ESU enrollment nor by an applicable LTSC lifecycle, local production use of any future executor remains prohibited until an approved, supported security-maintenance arrangement exists.

## 3. WP00 E1 acceptance changes

Replace the former requirement for Windows 11 Enterprise x64 local acceptance with the following:

- Record Windows 10 edition, servicing channel, version, and build as engineering environment facts. Track ESU/LTSC security-maintenance evidence separately under the production security gate; it is not a WP00 E1 engineering closure prerequisite.
- Record exact Git, Node.js, Python, and Firefox versions.
- Run the project-required Python checks under Python 3.12; keep the project version pin unchanged.
- Run JavaScript checks, extension build/package checks, and the Windows 10 native smoke suite.
- Preserve the Windows Server 2022 CI checks and require their success.
- Record commands, exit codes, test counts, build commit SHA, and the security-state assertions.
- Keep WP00 E1 BLOCKED until all applicable exit criteria are evidenced.

The previously reported Python 3.10 test results remain historical user-reported evidence only. They do not satisfy the Python 3.12 baseline requirement.

WP01 E1 remains gated by WP00 E1 closure. This platform decision does not authorize skipping or weakening that dependency.

## 4. CI and compatibility policy

- Keep Windows Server 2022 in CI unchanged.
- Windows Server 2022 CI success is necessary but does not replace native Windows 10 smoke evidence.
- Native Windows 10 acceptance is necessary for the selected local target but does not replace CI.
- Do not add a Windows 11 local acceptance requirement.
- Do not infer Windows 10 compatibility on every edition, servicing channel, architecture, or build from this single machine's evidence.
- Any future change to the local target, CI runner, runtime baseline, or supported servicing channel requires a separate reviewed decision.

## 5. Security invariants — unchanged

This platform decision changes no execution authority:

- `execution_enabled=false`
- `git_status_executor_v1.enabled=false`
- All Executors remain disabled.
- Production Credential Issuer remains Disabled.
- No production Token, Attempt, or Idempotency is created.
- No process is started; no Shell/PowerShell task is run.
- No automatic confirmation, click, or send is permitted.
- No Native Host installation, Registry, ACL, or DPAPI changes are authorized by this document.

Completing WP00 E1 or passing CI does not automatically enable an Executor. WP12 and all later execution approvals retain their independent gates.

## 6. Decision outcome

**Approved target:** Windows 10 Enterprise 22H2 x64 for local engineering and native acceptance, subject to the servicing/security qualification above.

**Unchanged:** Windows Server 2022 CI, Node.js baseline, Python 3.12 baseline, implementation order, and all execution/security gates.

**Current status:** WP00 E1 remains BLOCKED / NOT CLOSED. This document records the approved target-platform change; it is not an acceptance report.

## 7. 2026-12-11 clarification: engineering acceptance is separate from ESU production qualification

The user explicitly decided on 2026-12-11 to continue CLEA engineering acceptance now and treat ESU/security-servicing verification as an independent production security gate.

This later decision supersedes the ESU-related WP00 closure wording in Section 3:

- WP00 E1 engineering closure does **not** require ESU enrollment or servicing status to be proven.
- ESU/LTSC status may remain `UNKNOWN` while Windows 10 engineering checks, Python 3.12 validation, tests, build/package checks, Firefox smoke, CI evidence, and security-invariant checks proceed.
- Record the observed Windows edition/version/build as engineering environment facts; do not misrepresent them as proof of security-update coverage.
- Before any future real Executor is approved for production use on this machine, a separate security review must establish valid, applicable OS security maintenance (for example, active ESU coverage or an applicable supported LTSC lifecycle).
- If such coverage cannot be established, production execution remains prohibited. Documentation, development, and non-production engineering validation may continue subject to the existing safety controls.

This clarification changes only the placement of the ESU gate. It does not change the Windows 10 engineering target, Python 3.12 project baseline, Windows Server 2022 CI baseline, implementation order, or any execution authority.

## 8. Current security posture

- `execution_enabled=false`
- `git_status_executor_v1.enabled=false`
- All Executors disabled.
- Production Credential Issuer Disabled.
- No production Token / Attempt / Idempotency.
- No Native Host or Git Runtime installation authorized.
- No Registry / ACL / DPAPI modification authorized.
- No process launch, shell task, automatic confirmation, or automatic send.
