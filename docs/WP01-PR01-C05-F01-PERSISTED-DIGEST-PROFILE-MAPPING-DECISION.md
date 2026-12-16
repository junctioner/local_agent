# WP01 PR01 — C05-F01 Persisted Digest Profile Mapping Decision

- Status: **PROJECT-OWNER RECOMMENDED MAPPING ADOPTED — TECHNICAL-OWNER CLAUSE APPROVAL AND INDEPENDENT REVIEW PENDING**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- PR: #102
- Decision authority: Project Owner, under the standing instruction to proceed with recommended values
- Assigned technical decision holder: `bjw` (role allocation recorded separately)
- Independent reviewer: **NOT APPOINTED**
- Schema / migration implementation: **NOT AUTHORIZED**

## 1. Decision and authority boundary

The project owner adopts the recommended disposition in this record for C05-F01. This is a project-owner design decision and a direction for the assigned technical decision holder to review. It is not represented as a personal approval or authored decision by `bjw`. The technical-owner clause approval and independent review remain open.

The objective is to ensure that an immutable persisted TaskRevision contains enough version identity to select exactly one digest-verification contract, without adding a new database column if the existing `schema_version` field can carry the composite contract identifier.

## 2. Adopted recommended disposition

**Use the existing `task_revisions.schema_version` field as a three-component composite contract identifier**, containing:

1. Task Protocol schema version;
2. canonicalization profile/version;
3. TaskRevision digest profile/version.

For the C-01 v1 candidate, the proposed exact value is:

```text
task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1
```

The three components map exactly as follows:

| Persisted component | Exact value | Meaning |
|---|---|---|
| Task Protocol schema | `task-schema/1.0` | Payload contract |
| Canonicalization profile | `rfc8785/1` | RFC 8785/JCS canonicalization behavior |
| TaskRevision digest profile | `clea-task-revision-jcs-sha256-v1` | Complete TaskRevision envelope and SHA-256 construction profile |

The corresponding C-01 envelope members remain:

- `task_schema_version = "task-schema/1.0"`;
- `canonicalization_version = "rfc8785/1"`;
- `digest_profile = "clea-task-revision-jcs-sha256-v1"`.

The persisted composite `TaskRevision.schema_version` is a contract selector, not a replacement for any of the three envelope members. A verifier must parse/resolve the persisted composite value through the normative version registry and confirm exact equality with all three envelope identifiers before recomputing the digest.

## 3. Exact grammar and registry requirements

The proposed grammar is:

```text
ContractVersion = TaskProtocolSchema "+" CanonicalizationProfile "+" TaskRevisionDigestProfile
```

For this profile, the only proposed v1 tuple is the exact value in §2.

The normative registry must define:
- case-sensitive ASCII identifiers;
- exactly three non-empty components;
- exactly two literal `+` separators;
- no whitespace, escaping, normalization, aliases, implicit defaults, or reordered components;
- one-to-one mapping from the complete persisted ContractVersion to exactly one supported envelope/digest profile;
- rejection of unknown, partial, duplicate, ambiguous, malformed, or unsupported values;
- equality checks between the persisted composite value and the three identifiers selected for the envelope.

The identifiers themselves must not contain the `+` separator. A future grammar change requires an explicitly versioned ContractVersion grammar and compatibility decision.

## 4. Why this is the recommended option

1. **No additional persisted column:** retain the existing M2.9.2 seven-field TaskRevision row shape.
2. **No implicit profile inference:** the digest profile is explicitly represented in the persisted version selector, not inferred from the current Host default.
3. **Future profile evolution:** a new digest profile receives a new composite ContractVersion even if the Task Protocol and canonicalization profile remain unchanged.
4. **Self-consistency:** the profile identifier is present both in the persisted selector and the digest envelope; the verifier checks they match.
5. **Historical separation:** old PR01-D payload digests remain governed by their original payload-only rule and are not reclassified as this TaskRevision profile.

This recommendation extends the existing M2.9.3 concept of a composite TaskRevision contract identifier and the M2.10.6 example ContractVersion format. It does not claim that `canonical-json/1` is an alias for `rfc8785/1`.

## 5. Compatibility and historical rules

- The candidate value `task-schema/1.0+rfc8785/1` is not sufficient to select a TaskRevision digest profile under this three-component rule. It must not be silently assigned the v1 digest profile.
- The illustrative M2.9.3/M2.10.6 value `task-schema/1.0+canonical-json/1` remains an example only; it is not an approved alias or migration mapping.
- Any historical row with a two-component, unknown, or otherwise unmapped value remains legacy/unclassified until a separately approved mapping establishes its actual semantics.
- No historical row is rewritten, backfilled, or assigned a profile by inference.
- Unknown or unsupported ContractVersion values fail closed; no current-default fallback is permitted.
- The existing `task_digest` column continues to hold the lowercase 64-character SHA-256 digest, conditional on approval of the complete C-01 envelope.
- The existing `canonical_payload_json` byte-preservation requirement remains unchanged.

## 6. Required owner clause decisions

The assigned technical decision holder must explicitly review and disposition:

| Decision | Required confirmation |
|---|---|
| F01-A | Approve the three-component ContractVersion concept |
| F01-B | Approve exact v1 value `task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1` |
| F01-C | Approve exact grammar, separator and fail-closed registry rules |
| F01-D | Confirm no additional digest-profile column is required |
| F01-E | Confirm legacy/two-component values remain unmapped absent a separate historical decision |

The technical owner may approve, reject, or request revision. No owner response is fabricated by this record.

## 7. Source alignment

- M2.9.3 §4.3 defines `TaskRevision.schema_version` as a persisted composite contract identifier containing Task Protocol schema version and canonicalization version, with canonicalization participating in the digest envelope.
- M2.10.6 §4.4 defines `ContractVersion` as a fixed-format string and gives `task-schema/1.0+canonical-json/1` as an example, not an exclusive grammar or approved alias.
- C-01 candidate v1 includes the three identifiers in its envelope but its proposed persisted value currently contains only the Task Protocol and canonicalization components.
- C-03 candidate v1 explicitly identifies the resulting digest-profile selection ambiguity and leaves open whether another persisted field is needed.

This decision resolves that ambiguity at the project-owner proposal level by placing all three identifiers in the existing composite version field. The exact grammar/value still requires technical-owner clause approval and independent review.

## 8. Gate disposition

| Gate | Status |
|---|---|
| Project-owner recommended disposition | ADOPTED |
| C05-F01 project-owner design position | RESOLVED AT PROJECT-OWNER LEVEL |
| TR-DIGEST technical-owner approval | PENDING |
| M2.9.2 technical-owner approval | PENDING |
| Independent review | NOT PERFORMED |
| C-01/C-03 candidate revision | REQUIRED after technical-owner disposition |
| Schema / migration implementation | NOT AUTHORIZED |
| TaskRevision implementation | NOT AUTHORIZED |

## 9. Explicit non-authorization

This record does not:
- claim that `bjw` personally approved or authored the decision;
- amend the authoritative M2.9.2 or M2.9.3 baseline documents;
- authorize DDL, schema, migration, adapter, Port, Repository, UoW, or runtime changes;
- generate golden vectors or claim cross-runtime test evidence;
- appoint or contact an independent reviewer;
- authorize TaskRevision implementation, Executor activation, production credential issuance, or real process execution;
- merge PR #102 or change its Draft state.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.


## 10. Superseding technical closure — 2026-12-16

The earlier status and approval language in this historical decision record is superseded by `docs/WP01-PR01-C05-F01-C03-CONTRACTVERSION-REGISTRY-AND-COMPATIBILITY-CLOSURE.md`.

**Current disposition: F01 CLOSED — DESIGN.** The exact v1 selector remains `task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1`; it is an opaque exact-match registry key whose descriptor explicitly records the three semantic components. Do not split or normalize the key. The generic ContractVersion Value Object performs lexical validation only; TaskRevision support is resolved by the immutable Application-level registry. Two-part values and the illustrative `canonical-json/1` example remain unsupported and unmapped. No extra digest-profile column is required.

The project's single-developer workflow supersedes §§6, 8 and 9 approval/reviewer/implementation-authorization gates. Runtime implementation, registry tests, golden vectors and cross-runtime evidence remain outstanding engineering acceptance work; they are not evidence that this design is open. No runtime/DDL/migration/adapter/test change is claimed.
