# CLEA — ChatGPT Local Execution Agent

CLEA connects observable ChatGPT page responses with a future, policy-controlled Windows local agent.

## Current response-processing milestone: content-type analysis (no automatic task creation or execution)

The Firefox extension currently:
- Observes visible ChatGPT messages on chatgpt.com and chat.openai.com.
- Extracts visible text, code blocks, links, images, tables, and file metadata.
- Stores up to 500 response records locally.
- Identifies assistant responses through ChatGPT's response DOM metadata (`data-dil-message-id` / `data-dil-response`) and processes the captured response content.
- Analyzes each captured content segment independently by its actual content type: prose, Markdown, JSON, XML, HTML, language-labelled code, tables, images, links, and file metadata.
- Does not require a CLEA-specific JSON envelope, protocol field, or special text marker. JSON remains an ordinary content format, not a task-transport protocol.
- Keeps content-format classification separate from task-intent recognition; identifying a code block or JSON document never authorizes execution.
- Maintains task lifecycle transition rules and state history.
- Deduplicates identical task payloads globally by `task_id`, merging their source response IDs.
- Evaluates validated tasks during ingestion and records the policy result in task state/history; evaluation never authorizes execution.

### M2.3.4 versioned internal extension messaging

`extension/message-contract.js` defines a versioned allowlist and structured request/result envelope. The content script acknowledges `CLEA_CONTENT_PING`; the background accepts only known internal message types, validates response-upsert sources, serializes storage writes, and returns explicit acknowledgements. The sidebar checks background connectivity and probes the active tab through the background. Missing content receivers are reported as `CONTENT_RECEIVER_UNAVAILABLE` instead of surfacing as an unhandled messaging rejection. No arbitrary message forwarding, Native Host connection, or command execution is added.

See `docs/M2.3.4-INTERNAL-MESSAGING.md`.

### M2.3.5 end-to-end capture reliability

The content script now treats a response fingerprint as captured only after the background acknowledges the storage upsert. Failed upserts receive bounded retries with backoff, and a newer version observed while an earlier upsert is in flight is rescanned after completion. This is best-effort retry, not a durable offline queue. The Firefox end-to-end acceptance checklist is `tests/M2.3.5-E2E-TEST-PLAN.md`; the live Firefox checks were completed for user/assistant capture, deduplication, refresh recovery, and final long-response persistence. Streaming intermediate snapshots were not separately instrumented.

### M2.3.3 policy-to-task lifecycle integration

The legacy protocol candidate-ingestion path is being retired; `extension/content-type-router.js` now classifies response segments without creating tasks; `extension/language-code-analyzers.js` summarizes Java, Python, PowerShell, JavaScript, and TypeScript code structure without executing it. A denied task transitions from `validated` to `rejected` with its policy code, message, and timestamp persisted. A matching candidate transitions to `pending_policy`; this is not approval. Evaluator errors fail closed. Only `validated` tasks are evaluated, so repeated observations cannot re-evaluate or regress advanced states. Policy-rejected canonical tasks retain their task payload for correct task_id deduplication. No Native Host, executor, or local command is invoked. See `docs/M2.3.3-POLICY-TASK-INTEGRATION.md`.

### M2.3.2 policy evaluation

`extension/policy-evaluator.js` exports `CLEA_POLICY_EVALUATE(task)`. It checks executor/action allowlists, exact parameter names, required values, integer bounds, absolute paths, path traversal, UNC/network paths, authorized roots, timeout limits, and mandatory local confirmation. Current authorized roots are empty, so filesystem and Git path tasks are denied with `NO_AUTHORIZED_ROOTS`. Even a future `allow_candidate` result always has `execution_allowed: false` and `requires_confirmation: true`. See `docs/M2.3.2-POLICY-EVALUATOR.md`.

Run evaluator tests with `node --test tests/policy-evaluator.test.js`; do not mark them passed until actually executed.
- Preserves the original task and records a visible conflict if a different payload reuses an existing `task_id`.
- Legacy task records remain available for compatibility; newly captured responses are not converted into tasks by a JSON envelope parser.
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

## Install for development

1. Build the extension with `node .\\scripts\\build-extension.mjs`.
2. Open Firefox and navigate to `about:debugging#/runtime/this-firefox`.
3. Choose **Load Temporary Add-on…** or reload the existing CLEA add-on.
4. Select `dist\\manifest.json`.
5. Open a ChatGPT conversation and open the CLEA sidebar.

The manifest declares the fixed Firefox add-on ID `clea@junctioner.local`. Keep this ID unchanged after installation: it is also the Native Messaging allowlist identity. Temporary add-ons are still unloaded when Firefox restarts, and Firefox may clear their storage on unload; a fixed ID prevents random identity changes but does not make temporary-add-on storage durable. For persistent use, install a signed/stable package and retain the same Firefox profile.

## Local storage

- `clea.responses`: up to 500 captured response records.
- `clea.protocolTasks`: canonical validated task records and policy decisions.
- `clea.protocolTaskConflicts`: conflicting payloads that reused an existing task ID.

## Response identification and security boundary

Captured page content is untrusted data. ChatGPT DOM message IDs identify and correlate messages; they do not identify tasks or grant authority. A task candidate is recognized only when the entire assistant response is a valid CLEA-RESPONSE 1.0 envelope: raw JSON text, or one complete JSON code block with no surrounding visible prose. The content record must contain exactly one non-empty `text` or `code` item. Multiple segments, multiple blocks, extra prose, links, images, files, tables, ordinary JSON, and bare Task DTOs fail closed. The parser does not extract JSON substrings or concatenate content fragments. Protocol parsing additionally requires `status=observed` and an explicit `completion_status=confirmed`; the current DOM adapter deliberately leaves the completion state unconfirmed when it only observes that the stop-generation control is absent.

The envelope's `task` value is the inner Task Protocol 1.0 DTO. `response_id` is retained as source provenance; `task_id` is the logical task identity. Invalid input creates no validated task candidate. Parsing does not call Native Messaging, the Host, or any executor. A validated candidate is not approval or authorization. Host validation, local policy, explicit confirmation, and executor enablement remain separate gates. Global execution and all executors remain disabled.


### M2.4.1 Native Messaging contract (design only)

The Firefox Background ↔ Windows Native Host application contract is documented in `docs/M2.4.1-NATIVE-MESSAGING-CONTRACT.md`. It defines the Native Messaging frame, versioned JSON envelope, hello/health-check handshake, request correlation, exact extension allowlisting, failure behavior, and security boundaries. This is a design milestone only: no Native Host implementation, task dispatch, executor, file operation, or local command is enabled. The global execution switch remains disabled.


### M2.4.4 Native Host task intake and registration (no execution)

The Host now negotiates a separate `task_submit` capability, independently validates CLEA 1.0 task objects, and stores accepted tasks in a bounded SQLite registry under the dedicated CLEA application-data directory. Identical resubmissions are idempotent; conflicting payloads reusing a task ID are rejected. The sidebar exposes a manual receive-only registration action for structurally valid tasks with a recorded policy result; policy-denied tasks remain denied after registration. The Background re-reads the canonical task from extension storage before sending it and stores the Host receipt. Host task status is `received`; execution remains disabled. GitHub Actions run [#85](https://github.com/junctioner/local_agent/actions/runs/48298207974) passed: extension/sidebar syntax checks, JavaScript 42/42, and Python Host 32/32. **Real Windows + Firefox task-registration acceptance passed (2026-12-09):** the user confirmed the task was registered with a first-registration Host receipt, local policy remained denied for the unapproved path, execution stayed disabled, and the SQLite row was persisted with status `received`. The user inspected the database and confirmed exactly one row for the test task ID. A second submission returning `duplicate` has not yet been manually verified. See `docs/M2.4.4-TASK-INTAKE.md`.

### M2.5.2 task result return infrastructure (read-only)

The Windows Host now has a bounded internal `TaskStore.record_result()` interface and immutable SQLite result records. A separate `task_result_query` capability exposes read-only lookup to Firefox; the Background requires a prior Host receipt and stores the result snapshot, and the Sidebar can display the bounded result text. Result reports are marked `source=host_internal` and `execution_verified=false`; they do not change the task status, which remains `received`. No result-submission message, executor, or task runner is exposed. No result is created by running a task in this milestone, and result text is not inserted into the ChatGPT composer. See `docs/M2.5.2-TASK-RESULT-RETURN.md`.

### M2.5.1 Windows task status query (read-only)

The Host now negotiates a separate `task_query` capability and supports `task_get` by task ID. The query returns only registry metadata (status, timestamps, payload fingerprint) and never returns task parameters. The Background requires a prior successful registration receipt before querying and stores the returned Host snapshot. The sidebar exposes a manual **查询 Windows 任务状态** action. Missing tasks do not create a database; SQLite lookup uses read-only mode. The registry status remains `received`, the reserved result field is null, and execution remains disabled. No automatic polling is used. See `docs/M2.5.1-TASK-STATUS-QUERY.md`.

### M2.4.3 Firefox ↔ Windows Native Messaging (health check only)

The Firefox Background now uses `runtime.connectNative` to perform a versioned `hello/hello_ack` handshake followed by `ping/pong`. The sidebar exposes the actual runtime extension ID and a manual Native Host connectivity check. `host/install_native_host.ps1` registers the host for the current Windows user and requires the exact extension ID supplied by the user; it does not guess or hardcode a temporary add-on ID. The only advertised capability is `health_check`; execution remains disabled. See `docs/M2.4.3-NATIVE-MESSAGING-INTEGRATION.md`. **Real Windows + Firefox acceptance passed (2026-12-09):** the user confirmed extension ID `97e16c55ef1d4ace3d657856cb5561922ee3720b@temporary-addon`; the sidebar reported `连接成功 · Host 0.1.0 · 能力：health_check · 执行：关闭`. This confirms the actual Native Messaging launch, handshake, and ping/pong path. The ID is from a temporary add-on and must not be treated as a permanent identifier; if Firefox assigns a different ID, rerun the registration script.

### M2.5.4 stable Firefox add-on identity

The extension declares `browser_specific_settings.gecko.id = "clea@junctioner.local"`. The ID must remain stable because Native Messaging allowlisting and extension-scoped storage depend on the add-on identity. The Native Host installer reads this ID from the root `manifest.json`; it no longer requires users to copy a generated temporary ID. An optional supplied ID is accepted only when it exactly matches the manifest.

After loading the fixed-ID build, run `.\host\install_native_host.ps1` once to align the current-user Native Messaging manifest. This updates the registry entry and generated `host\clea_native_host.json`; it does not touch `%LOCALAPPDATA%\CLEA\state.sqlite3`.

**Storage recovery limitation:** data from a different temporary add-on ID is not automatically visible to this fixed-ID extension. Firefox can clear `storage.local` when a temporary add-on is unloaded. Do not remove an old extension if it is still loaded and may contain the earlier records; export or verify those records first. A fixed ID prevents future random IDs but cannot restore storage already cleared by Firefox.

## M2.4.2 Windows Native Host skeleton

Added `host/clea_native_host.py`, a Python Native Messaging host that validates framed UTF-8 JSON, negotiates the CLEA-NM v1 handshake, and supports health-check ping/pong only. It enforces the 256 KiB frame limit, strict envelope validation, per-session request ID uniqueness, and stdout/stderr separation. It does not implement task submission, executors, shell commands, filesystem actions, network listeners, or elevation. Tests are in `tests/test_native_host.py`; GitHub Actions runs them with Python 3.12. Host registration and Firefox `runtime.connectNative` integration are deferred to M2.4.3.


### Sidebar build identity

The sidebar displays the extension version, source branch, exact short commit SHA, and build timestamp. These values are generated from the local Git checkout rather than guessed from the current GitHub default branch.

For a reproducible development build on Windows (Node.js 22+):

```powershell
node .\scripts\build-extension.mjs
```

Then load `dist\manifest.json` in Firefox via `about:debugging#/runtime/this-firefox`. Loading the repository root directly remains supported, but its fallback metadata explicitly says `未构建（源码目录）` because a browser extension cannot reliably inspect the enclosing Git checkout. The build output is written to `dist\` and does not modify the source tree.


### M2.5.3 result-to-draft handoff (manual, never sent)

When a task has a previously queried Windows result snapshot, the Sidebar offers **准备回填到 ChatGPT 草稿**. The Background rechecks the canonical task, Host receipt, and unverified result flags before preparing a bounded plain-text draft. It targets only the active supported ChatGPT tab. The content script refuses insertion if the composer contains any text, inserts text only, verifies the visible composer contents, and never clicks Send or simulates Enter. A missing composer, non-ChatGPT tab, non-empty composer, or failed verification is reported without replacing existing content. The draft explicitly labels the report as `host_internal` and `execution_verified=false`; it is not proof that a task ran. See `docs/M2.5.3-RESULT-DRAFT-HANDOFF.md`.
