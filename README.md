# CLEA — ChatGPT Local Execution Agent

CLEA connects observable ChatGPT page responses with a future, policy-controlled Windows local agent.

## Current milestone: M2.3.1 local policy rule catalog (deny-by-default, no execution)

The Firefox extension currently:
- Observes visible ChatGPT messages on chatgpt.com and chat.openai.com.
- Extracts visible text, code blocks, links, images, tables, and file metadata.
- Stores up to 500 response records locally.
- Detects only explicitly marked `<!-- CLEA:BEGIN --> ... <!-- CLEA:END -->` blocks in assistant text.
- Parses and structurally validates CLEA 1.0 task envelopes.
- Maintains task lifecycle transition rules and state history.
- Deduplicates identical task payloads globally by `task_id`, merging their source response IDs.
- Preserves the original task and records a visible conflict if a different payload reuses an existing `task_id`.
- Stores protocol candidates in `clea.protocolTasks` and ID conflicts in `clea.protocolTaskConflicts`.
- Does **not** evaluate local execution policy, request approval, execute validated tasks, connect to a Native Messaging host, or send messages.
- Does not initiate attachment downloads; attachment data remains metadata-only. Firefox download-event observation is deferred and its permission is not requested.

A validated task is not an authorization to execute. M2.3.1 adds only a read-only policy catalog; global execution remains disabled. Policy evaluation, path authorization, and explicit user approval remain separate later milestones.

## M2.3.1 policy catalog

- Candidate read-only actions: Git `status`, `diff`, `log`, `branch_list`; Data `json_validate`, `csv_inspect`.
- All executors remain disabled and the global execution switch is false.
- File, Python, PowerShell, and Workflow actions are not opened.
- Authorized filesystem roots are empty; path traversal, overwrite, delete, shell interpretation, network access, and elevation are denied.
- Every task requires local confirmation; protocol fields cannot override this rule.
- See `docs/M2.3.1-POLICY-RULES.md`. The policy catalog is loaded by the extension but is not yet an evaluator.

## Install for development

1. Open Firefox and navigate to `about:debugging#/runtime/this-firefox`.
2. Choose **Load Temporary Add-on…** or reload the existing temporary add-on.
3. Select this repository's `manifest.json`.
4. Open a ChatGPT conversation and open the CLEA sidebar.

Temporary add-ons are removed when Firefox restarts; load the manifest again for subsequent sessions.

## Local storage

- `clea.responses`: up to 500 captured response records.
- `clea.protocolTasks`: canonical task records and rejected protocol blocks.
- `clea.protocolTaskConflicts`: conflicting payloads that reused an existing task ID.

## Security boundary

Captured page content is untrusted data. Only exact CLEA markers in assistant text are considered protocol candidates. Ordinary JSON and code blocks are ignored. No captured task is executed in M2.2.1. Protocol fields never grant local permissions or disable user confirmation.
