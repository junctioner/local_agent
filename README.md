# CLEA — ChatGPT Local Execution Agent

CLEA connects observable ChatGPT page responses with a future, policy-controlled Windows local agent.

## Current milestone: M1 capture-only

This repository currently contains the first Firefox extension scaffold. M1 is deliberately read-only:

- Observes visible ChatGPT message elements on chatgpt.com and chat.openai.com.
- Extracts visible text, code blocks and language labels, links, image references, table rows, and visible file metadata.
- Upserts response records into Firefox local extension storage, with a bounded history of 500 records.
- Displays captured records in the Firefox sidebar.
- Does **not** parse or execute CLEA tasks.
- Does **not** connect to a Native Messaging host.
- Does **not** download attachments or send messages.

## Install for development

1. Open Firefox and navigate to `about:debugging#/runtime/this-firefox`.
2. Choose **Load Temporary Add-on…**.
3. Select this repository's `manifest.json`.
4. Open a ChatGPT conversation on chatgpt.com.
5. Open the Firefox sidebar and select CLEA.

Temporary add-ons are removed when Firefox restarts; load the manifest again for subsequent sessions.

## Current data model

Each captured record contains a locally generated response ID, nullable conversation/message IDs when the page exposes no reliable identifier, role, capture status/time, content segments, content hash, and source URL.

Content segment types currently include `text`, `code`, `link`, `image`, `file`, and `table`. Attachment segments are metadata only; a visible link does not imply that its underlying file was downloaded or verified.

## M1 limitations

ChatGPT's DOM is not a stable public API. The adapter uses observable DOM attributes and conservative fallbacks; selectors may need adjustment as the site changes. Content scripts can only collect information rendered and accessible in the current page. This is not network interception and does not bypass access controls.

## Security boundary

Captured page content is untrusted data. No captured text, code, JSON, or protocol block is executed in M1. Future execution support must be implemented separately behind Native Host validation, local allowlists, and explicit user approval.
