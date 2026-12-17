# TaskRevision Digest v1 — Normative Contract

- Status: adopted implementation baseline for the fresh-install runtime path
- Contract version: `task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1`
- Scope: immutable TaskRevision identity only; not an authorization token or secret
- Safety: no database migration, no production database access, no task execution

## 1. Purpose and digest separation

The existing PR01-D digest is the payload digest:

`payload_digest = SHA-256(JCS(task_payload))`

It remains useful as a byte-level checksum of the canonical Task Protocol payload. It is not the authoritative TaskRevision digest.

TaskRevision v1 uses a separate version-bound, domain-separated digest. Persist this value in `task_revisions.task_digest`; persist the exact composite contract version below in `task_revisions.schema_version`.

## 2. Exact profile identifiers

| Component | Exact value |
|---|---|
| Task Protocol schema | `1.0` |
| Canonicalization profile | `rfc8785/1` |
| TaskRevision digest profile | `clea-task-revision-jcs-sha256-v1` |
| Persisted composite schema_version | `task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1` |
| Hash | SHA-256 |
| Output | 64 lowercase hexadecimal characters |

The composite value is case-sensitive. Unknown, partial, legacy-unmapped, or unsupported values fail closed. No fallback or inferred mapping is permitted.

## 3. Exact digest envelope

Construct a JSON object with exactly these four members:

```json
{
  "task_protocol_schema_version": "1.0",
  "canonicalization_profile": "rfc8785/1",
  "digest_profile": "clea-task-revision-jcs-sha256-v1",
  "payload": { "...": "the complete validated Task Protocol 1.0 object" }
}
```

The payload is the complete validated Task Protocol object, including only fields actually supplied and accepted by Task Protocol 1.0. Do not add defaults, remove optional fields, normalize strings, or reorder arrays.

Canonicalize the entire envelope using RFC 8785/JCS UTF-8 bytes. JCS object property ordering determines byte order; the illustrative JSON member order above is not a serialization instruction.

## 4. Exact hash input framing

The exact domain-separation prefix is these bytes:

`43 4c 45 41 2d 54 41 53 4b 2d 52 45 56 49 53 49 4f 4e 2d 44 49 47 45 53 54 00 76 31 00`

That is ASCII `CLEA-TASK-REVISION-DIGEST`, followed by NUL, ASCII `v1`, followed by NUL.

The digest is:

`task_digest = SHA-256(domain_separator || JCS(envelope))`

There is no length prefix, trailing delimiter, newline, BOM, or second serialization pass. Store the lowercase hexadecimal digest.

## 5. Payload persistence

- `canonical_payload_bytes` are the RFC 8785 bytes of the complete Task Protocol payload alone.
- `payload_digest` is SHA-256 of those payload bytes and retains the historical PR01-D meaning.
- `task_digest` is the version-bound digest defined in this document.
- `schema_version` stores the exact composite value in §2.
- The persisted payload text must round-trip to the exact canonical UTF-8 bytes. Do not parse and reserialize it during persistence.

## 6. Idempotency and contradiction rules

For one task_id:

1. Same composite schema_version, same task_digest, and byte-identical canonical payload is an idempotent duplicate of the existing immutable revision.
2. Same task_digest with different canonical payload bytes or different schema_version is an integrity contradiction and must fail closed.
3. Different task_digest may create a new immutable revision only under a separately authorized revision workflow; initial Task Intake must not mutate an existing revision.
4. A different digest for an already-used task_id is a task ID conflict. Preserve the original task and record the existing conflict fact/event; never overwrite it.

## 7. Fixed vector

Input Task Protocol payload:

```json
{"protocol":"CLEA","version":"1.0","task_id":"task-1234","task_type":"git","title":"Inspect repository","executor":"git","action":"status","parameters":{}}
```

Expected canonical payload bytes:

```text
{"action":"status","executor":"git","parameters":{},"protocol":"CLEA","task_id":"task-1234","task_type":"git","title":"Inspect repository","version":"1.0"}
```

Expected payload digest:

`b032712165c5dad303c9316a439bfe88c82d8884161d6a4fdc2d7cb51eaf0dc3`

Expected JCS envelope bytes:

```text
{"canonicalization_profile":"rfc8785/1","digest_profile":"clea-task-revision-jcs-sha256-v1","payload":{"action":"status","executor":"git","parameters":{},"protocol":"CLEA","task_id":"task-1234","task_type":"git","title":"Inspect repository","version":"1.0"},"task_protocol_schema_version":"1.0"}
```

Expected TaskRevision digest:

`1aa514477af8595073f0215aecfff7ccbaceae41f040ea2807e6e04eaef993cf`

## 8. Implementation boundary

This contract does not implement Task Intake, database access, migration, authorization, token issuance, attempt creation, or execution. It provides the immutable versioned identity required before those workflows persist a TaskRevision.
