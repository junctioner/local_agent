# CLEA response-envelope protocol — retired

**Status: Deprecated and not loaded by the Firefox extension.**

The former CLEA-RESPONSE JSON envelope and Task Protocol response-identification mechanism have been retired. CLEA no longer requires ChatGPT to emit a dedicated JSON envelope, protocol fields, or special text markers.

Current response handling is content-type driven:

1. The ChatGPT adapter captures ordered content fragments.
2. The content-type router classifies each fragment as prose, Markdown, JSON, XML, HTML, code, table, image, audio, video, file, link, or another supported type.
3. Format classification does not infer task intent and does not authorize execution.
4. Future format-specific handlers must produce reviewable results and remain subject to local policy and explicit user confirmation.

JSON remains supported as an ordinary data format (for example, validating or saving a JSON document). It is not a CLEA communication protocol.

Historical task and Native Host records are retained for compatibility. This document is kept only as a migration notice; its former envelope requirements are no longer normative.
