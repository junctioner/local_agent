# M2 protocol-envelope test plan — retired

**Status: Superseded.** The dedicated CLEA-RESPONSE JSON envelope is no longer part of the active response-ingestion design.

Use `tests/content-type-router.test.js` for current content-format classification tests. Future format-specific handlers must add their own positive, negative, mixed-content, and safety tests. No content format may be treated as execution authorization.
