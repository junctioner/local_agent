# CLEA response task-identification design — superseded

**Status: Superseded by content-type-driven response processing.**

The former design required a dedicated CLEA-RESPONSE JSON envelope and a Task Protocol DTO in assistant responses. That requirement has been retired.

The current direction is:

- Capture each ChatGPT response as an ordered list of content fragments.
- Preserve the original fragment type and available metadata.
- Classify each fragment independently by content format.
- Dispatch supported formats to dedicated handlers in later implementation stages.
- Keep content format, task intent, task construction, policy decisions, user confirmation, and execution authorization as separate concerns.
- Never infer execution permission from the presence of code, JSON, shell commands, or any other content format.

No JSON envelope, protocol field, or special response marker is required. JSON is still a supported ordinary data format, not a task-transport protocol.

See `docs/CONTENT-TYPE-DRIVEN-ARCHITECTURE.md` for the active design.
