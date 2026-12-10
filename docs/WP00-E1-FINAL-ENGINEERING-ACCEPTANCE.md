# WP00 E1 Final Engineering Acceptance Record

- Record date: 2026-12-11
- Repository: \`junctioner/local_agent\`
- Acceptance scope: WP00 E1 engineering baseline only
- Approved local target: Windows 10 Enterprise 22H2 x64
- Final evidence baseline: runtime source commit \`b637e2e656487081e7bc069b7d9317a85cc7efed\`; documentation-only descendant \`2de6ce4477f90e8ce415df2f4eb973b0c34c6fca\`
- Evidence provenance: local results are user-reported command output and explicit Firefox acceptance; CI results are GitHub Actions records.
- Decision: engineering acceptance may close independently of the ESU production gate.

## 1. Acceptance summary

**WP00 E1 engineering baseline: PASS.**

The evidence below covers the approved Windows 10 local environment, project Python 3.12 baseline, JavaScript and Python tests, compile checks, extension build, Firefox local smoke, and required cross-platform CI.

This result does not approve production deployment, Native Host installation, production credentials, or any real Executor.

## 2. Local Windows environment

| Item | Observed value | Evidence |
|---|---|---|
| OS | Windows 10 Enterprise | User-provided system output |
| Display version | 22H2 | User-provided registry/system output |
| WindowsVersion | 2009 | User-provided system output |
| OS build | 19045.6456 (build family 19045) | User-provided system output |
| Firefox | 162.0 | User-provided version output |
| Git | 2.43.0.windows.1 | User-provided command output |
| Node.js | v22.22.1 | User-provided command output |
| Project Python | 3.12.7, 64-bit | \`py -3.12\` output |
| Python executable | \`D:\Develop\Python312\python.exe\` | \`sys.executable\` output |
| Diagnostic Python | 3.10.1 | Previously user-reported; not used as substitute for 3.12 |

Project \`.python-version\` remains 3.12. Node.js baseline and Windows Server 2022 CI baseline remain unchanged.

## 3. Python 3.12 local verification

The user ran the following from the repository root:

\`\`\`powershell
py -3.12 --version
py -3.12 -c "import sys; print(sys.executable); print(sys.version)"
py -3.12 -m unittest discover -s tests -v
py -3.12 -m compileall -q host tests
\`\`\`

Results:

| Check | Result |
|---|---|
| Python version | 3.12.7 |
| Python unit tests | 49 run, 49 passed, 0 failures |
| compileall | PASS; command returned success |

The complete test output ended with \`Ran 49 tests\` and \`OK\`. This is the project Python 3.12 baseline verification; Python 3.10 results are not used in its place.

## 4. JavaScript and extension build

On runtime source commit \`b637e2e656487081e7bc069b7d9317a85cc7efed\`, the user previously reported:

| Check | Result |
|---|---|
| JavaScript syntax check (\`node --check extension/background.js\`) | PASS |
| JavaScript unit tests | 61 tests, 61 passed, 0 failed |
| Extension build (\`node scripts/build-extension.mjs\`) | PASS |
| Build output | \`dist\` created |

Build metadata reported by the user:

- Extension version: \`0.1.0\`
- Branch: \`main\`
- Build commit: \`b637e2e65648\`
- Build timestamp: \`2026-12-10T22:48:57.998Z\`

The later commit \`2de6ce4477f90e8ce415df2f4eb973b0c34c6fca\` adds only the Firefox local acceptance record; it does not change runtime source. No claim is made that the local extension was rebuilt against the documentation-only commit.

## 5. Firefox 162.0 local smoke

The user explicitly reported the following checks against build commit \`b637e2e65648\`:

| Check | Result |
|---|---|
| Temporary extension load | PASS |
| Sidebar opens | PASS |
| Ordinary response observation | PASS |
| Full response display | PASS |
| Page refresh remains functional | PASS |
| No local command triggered | CONFIRMED |
| No automatic sending | CONFIRMED |
| Executor remains disabled | CONFIRMED |
| Reported exception | None |

This is a user-reported local smoke result, not a remotely executed browser test. No screenshot or browser console export was supplied.

## 6. GitHub Actions evidence

### Main branch CI

- Workflow: CLEA CI
- Run: [#342](https://github.com/junctioner/local_agent/actions/runs/48667960395)
- Commit: \`2de6ce4477f90e8ce415df2f4eb973b0c34c6fca\`
- Conclusion: SUCCESS

| Job | Result |
|---|---|
| Tests (windows-2022) | PASS |
| Tests (ubuntu-latest) | PASS |

Both jobs completed JavaScript syntax checks, Python compilation, JavaScript unit tests, Native Host unit tests, Firefox extension build, and built-package verification successfully.

The CI run is attached to the documentation-only descendant commit; it validates the current main branch workflow against the current tree. Local Python 3.12 and Firefox smoke results are separately identified above.

## 7. Repository synchronization and working tree

The user fast-forwarded local \`main\` from \`b637e2e\` to \`2de6ce4\`:

\`\`\`
2de6ce4 (HEAD -> main, origin/main, origin/HEAD)
docs: record WP00 E1 Windows 10 Firefox 162 acceptance
\`\`\`

The reported status is:

\`\`\`
## main...origin/main
?? dist-backup-before-draft-fix/
?? dist-backup-before-m26/
?? host/clea_native_host.json
\`\`\`

Tracked working tree is clean and local main matches origin/main. The three untracked paths are intentionally retained and were not included in this acceptance change. No \`git clean\` operation was performed.

## 8. Security invariants and exclusions

The user confirmed in the local Firefox acceptance that no local command was triggered, no automatic send occurred, and Executor remained disabled. The project security baseline remains:

- \`execution_enabled=false\`
- \`git_status_executor_v1.enabled=false\`
- All Executors disabled
- Production Credential Issuer Disabled
- No production Token / Attempt / Idempotency created
- No Native Host or Git Runtime installation authorized
- No Registry / ACL / DPAPI modification authorized
- No shell task or process execution authorized

WP00 E1 acceptance does not implement or authorize WP01–WP12 runtime architecture, Native Host production installation, credential issuance, or any real Executor.

## 9. Independent ESU production gate

Per the user's explicit decision, ESU / OS security-servicing verification is not a WP00 E1 engineering closure prerequisite. Its status may remain \`UNKNOWN\`.

Before any future real Executor is considered for production use on this machine, a separate security review must prove valid and applicable OS security-maintenance coverage. If that cannot be established, production execution remains prohibited.

This engineering acceptance does not imply that Windows 10 22H2 is receiving security updates or that production use is approved.

## 10. Final decision

**WP00 E1 engineering acceptance: PASS / CLOSED**, subject to the merge of this final acceptance record and its required PR checks.

**Next implementation gate:** WP01 E1 may be prepared only after this WP00 E1 final record is merged. WP01 E1 must still pass its own independent acceptance before WP02 E1 begins.

All Executor and production credential switches remain disabled.
