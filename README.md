# CLEA — ChatGPT Local Execution Agent

CLEA connects observable ChatGPT page responses with a future, policy-controlled Windows local agent.

## Current milestone: M2.5.3 result-to-draft handoff (no execution)

The Firefox extension currently:
- Observes visible ChatGPT messages on chatgpt.com and chat.openai.com.
- Extracts visible text, code blocks, links, images, tables, and file metadata.
- Stores up to 500 response records locally.
- Detects only explicitly marked `<!-- CLEA:BEGIN --> ... <!-- CLEA:END -->` blocks in assistant text.
- Parses and structurally validates CLEA 1.0 task envelopes.
- Maintains task lifecycle transition rules and state history.
- Deduplicates identical task payloads globally by `task_id`, merging their source response IDs.
- Evaluates validated tasks during ingestion and records the policy result in task state/history; evaluation never authorizes execution.

### M2.5.4 stable Firefox add-on identity

The extension declares the fixed Firefox add-on ID `clea@junctioner.local` in `browser_specific_settings.gecko.id`. Do not remove or change this ID after the extension is in use: Firefox uses the add-on identity for Native Messaging allowlisting and extension-scoped storage. The Native Host installer reads this ID directly from the root `manifest.json`; it rejects a conflicting manually supplied ID.

Build with `node .\\scripts\\build-extension.mjs`, then load `dist\\manifest.json` in Firefox. The ID shown in the CLEA sidebar should be `clea@junctioner.local`, not a generated `@temporary-addon` ID. After loading the fixed-ID build, run the Native Host installer once to align `allowed_extensions`:

```powershell
.\\host\\install_native_host.ps1
```

The script updates the current-user Native Messaging registry entry and the local generated `host\\clea_native_host.json`. It does not touch the SQLite task database. Execution remains disabled.

**Important storage limitation:** Firefox temporary add-ons are removed when unloaded, and Firefox may clear their extension storage. A fixed ID prevents future randomly generated IDs, but it cannot automatically import data from a different temporary add-on ID or restore data already cleared by Firefox. Do not remove an old extension if it is still loaded and contains data; first export/verify that data. For persistent development data, use a stable-ID installed build/profile rather than repeatedly loading unrelated temporary add-ons.

### M2.3.4 versioned internal extension messaging

`extension/message-contract.js` defines a versioned allowlist and structured request/result envelope. The content script acknowledges `CLEA_CONTENT_PING`; the background accepts only known internal message types, validates response-upsert sources, serializes storage writes, and returns explicit acknowledgements. The sidebar checks background connectivity and probes the active tab through the background. Missing content receivers are reported as `CONTENT_RECEIVER_UNAVAILABLE` instead of surfacing as an unhandled messaging rejection. No arbitrary message forwarding, Native Host connection, or command execution is added.

See `docs/M2.3.4-INTERNAL-MESSAGING.md`.

### M2.3.5 end-to-end capture reliability

The content script now treats a response fingerprint as captured only after the background acknowledges the storage upsert. Failed upserts receive bounded retries with backoff, and a newer version observed while an earlier upsert is in flight is rescanned after completion. This is best-effort retry, not a durable offline queue. The Firefox end-to-end acceptance checklist is `tests/M2.3.5-E2E-TEST-PLAN.md`; the live Firefox checks were completed for user/assistant capture, deduplication, refresh recovery, and final long-response persistence. Streaming intermediate snapshots were not separately instrumented.

### M2.3.3 policy-to-task lifecycle integration

`extension/policy-task-bridge.js` runs after protocol candidate upsert. A denied task transitions from `validated` to `rejected` with its policy code, message, and timestamp persisted. A matching candidate transitions to `pending_policy`; this is not approval. Evaluator errors fail closed. Only `validated` tasks are evaluated, so repeated observations cannot re-evaluate or regress advanced states. Policy-rejected canonical tasks retain their task payload for correct task_id deduplication. No Native Host, executor, or local command is invoked. See `docs/M2.3.3-POLICY-TASK-INTEGRATION.md`.

### M2.3.2 policy evaluation

`extension/policy-evaluator.js` exports `CLEA_POLICY_EVALUATE(task)`. It checks executor/action allowlists, exact parameter names, required values, integer bounds, absolute paths, path traversal, UNC/network paths, authorized roots, timeout limits, and mandatory local confirmation. Current authorized roots are empty, so filesystem and Git path tasks are denied with `NO_AUTHORIZED_ROOTS`. Even a future `allow_candidate` result always has `execution_allowed: false` and `requires_confirmation: true`. See `docs/M2.3.2-POLICY-EVALUATOR.md`.

Run evaluator tests with `node --test tests/policy-evaluator.test.js`; do not mark them passed until actually executed.
- Preserves the original task and records a visible conflict if a different payload reuses an existing `task_id`.
- Stores protocol candidates in `clea.protocolTasks` and ID conflicts in `clea.protocolTaskConflicts`.
- Does **not** request user approval, execute validated tasks, or connect to a Native Messaging host; policy evaluation is bookkeeping only.
- Does not initiate attachment downloads; attachment data remains metadata-only. Firefox download-event observation is deferred and its permission is not requested.

A validated task is not an authorization to execute. M2.3.1 adds the read-only policy catalog, M2.3.2 evaluates it, M2.3.3 records the result in the task lifecycle, and M2.3.4 adds a restricted internal messaging contract. Global execution remains disabled; path authorization and explicit user approval remain separate later milestones.

## M2.3.1 policy catalog

- Candidate read-only actions: Git `status`, `diff`, `log`, `branch_list`; Data `json_validate`, `csv_inspect`.
- All executors remain disabled and the global execution switch is false.
- File, Python, PowerShell, and Workflow actions are not opened.
- Authorized filesystem roots are empty; path traversal, overwrite, delete, shell interpretation, network access, and elevation are denied.
- Every task requires local confirmation; protocol fields cannot override this rule.
- See `docs/M2.3.1-POLICY-RULES.md`. The policy catalog is loaded by the extension but is not yet an evaluator.

## Local storage

- `clea.responses`: up to 500 captured response records.
- `clea.protocolTasks`: canonical task records, policy decisions, and rejected protocol blocks.
- `clea.protocolTaskConflicts`: conflicting payloads that reused an existing task ID.

## Security boundary

Captured page content is untrusted data. Only exact CLEA markers in assistant text are considered protocol candidates. Ordinary JSON and code blocks are ignored. No captured task is executed through M2.3.3. Protocol fields never grant local permissions or disable user confirmation.

### Native Host and task registration

The Native Host uses the current-user registry key `HKCU:\\Software\\Mozilla\\NativeMessagingHosts\\com.junctioner.clea`. Run `host\\install_native_host.ps1` after loading the stable-ID extension; the script reads the fixed extension ID from `manifest.json` and writes it to `allowed_extensions`. The Host stores received tasks and result reports in `%LOCALAPPDATA%\\CLEA\\state.sqlite3`. Re-registering the Native Host does not delete or recreate this database.

### Sidebar build identity

The sidebar displays the extension version, source branch, exact short commit SHA, and build timestamp. These values are generated from the local Git checkout rather than guessed from the current GitHub default branch.

For a reproducible development build on Windows (Node.js 22+):

```powershell
node .\\scripts\\build-extension.mjs
```

Then load `dist\\manifest.json` in Firefox via `about:debugging#/runtime/this-firefox`. Loading the repository root directly remains supported, but its fallback metadata explicitly says `未构建（源码目录）` because a browser extension cannot reliably inspect the enclosing Git checkout. The build output is written to `dist\\` and does not modify the source tree.

### M2.5.3 result-to-draft handoff (manual, never sent)

When a task has a previously queried Windows result snapshot, the Sidebar offers **准备回填到 ChatGPT 草稿**. The Background rechecks the canonical task, Host receipt, and unverified result flags before preparing a bounded plain-text draft. It targets only the active supported ChatGPT tab. The content script refuses insertion if the composer contains any text, inserts text only, verifies the visible composer contents, and never clicks Send or simulates Enter. A missing composer, non-ChatGPT tab, non-empty composer, or failed verification is reported without replacing existing content. The draft explicitly labels the report as `host_internal` and `execution_verified=false`; it is not proof that a task ran. See `docs/M2.5.3-RESULT-DRAFT-HANDOFF.md`.
