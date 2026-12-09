# M1 DOM fixtures

Add sanitized HTML fixtures here for the ChatGPT layouts that the adapter must support.

Required coverage before M1 acceptance:

- User and assistant messages with `data-message-author-role`.
- Streaming assistant message updates.
- Plain text and Markdown-like content.
- Code blocks with and without language classes.
- Links and images.
- Visible attachment/file metadata.
- Tables.
- Duplicate DOM updates and conversation navigation.

Fixtures must contain synthetic content only; do not commit personal conversations, access tokens, or private attachment URLs.
