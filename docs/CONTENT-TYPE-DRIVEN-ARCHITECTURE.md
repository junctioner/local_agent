# CLEA content-type-driven response processing

- Status: active migration design
- Branch: `refactor/content-type-driven-response-processing`
- Replaces: dedicated CLEA-RESPONSE JSON response envelope

## 1. Core decision

CLEA does not require ChatGPT to emit a proprietary JSON envelope, protocol field, or special text marker. ChatGPT responses are captured as ordered content fragments. Each fragment is classified by its actual content representation and can later be dispatched to a matching handler.

JSON remains an ordinary data format. A JSON document may be validated, saved, transformed, or displayed by a JSON handler, but it is not a CLEA command envelope.

## 2. Processing pipeline

```text
ChatGPT DOM
  -> ChatGPT adapter / message reader
  -> ordered response record
  -> content-type router
  -> format-specific handler registry
  -> handler result / proposed local operation
  -> policy checks
  -> explicit user confirmation
  -> authorized local capability
```

The current implementation completes capture, classification, safe per-format metadata analysis, and local persistence. Handlers do not create tasks, access files, or execute code.

## 3. Fragment formats

| Captured segment | Classification | Handler direction |
|---|---|---|
| text | plain_text or Markdown | text extraction, note/document drafting |
| text containing valid JSON | json | JSON validation, formatting, data inspection |
| text containing HTML/XML | html / xml | markup validation and file drafting |
| code with language metadata | code + language subtype | language-specific lint, save, compile, or run proposal |
| table | table | tabular extraction, CSV/worksheet drafting |
| image | image | image metadata, OCR/vision workflow |
| audio | audio | transcription/audio metadata workflow |
| video | video | frame/metadata/transcription workflow |
| file | file | attachment metadata and explicit acquisition workflow |
| link | link | URL metadata and user-approved retrieval |

Audio and video are recognized by the router when supplied as fragment types, but the current ChatGPT DOM reader does not yet acquire audio/video payloads. File capture remains metadata-only.

## 4. Mixed responses

A response may contain multiple fragment types. The router processes fragments independently and preserves their source order. It does not collapse the entire response into one format.

Example: prose + PowerShell code + JSON + table results in four independently classified fragments. A future orchestration layer may group related fragments into one reviewable proposal, but must preserve each fragment's provenance.

## 5. Safety boundaries

- Content type is descriptive metadata, not task intent.
- A code block never means "execute this code".
- JSON, XML, HTML, and Markdown content never means "run a command".
- The classifier and extension content handlers do not create tasks, call Native Messaging, access files, or execute anything.
- The host-side syntax validator parses source only. Python source is passed to `ast.parse`; PowerShell source is sent to a fixed Parser API script over stdin; JavaScript is passed to `node --check --input-type=module` over stdin. JavaScript parser startup clears inherited `NODE_OPTIONS` and `NODE_PATH`. Submitted source is never passed to an execution command. A missing parser or parser failure is reported as unavailable/unknown, never as syntax-valid.
- Unknown content types remain classified as `other`; they are not silently discarded.
- Mixed or ambiguous content remains available for review rather than being guessed into an executable action.
- Completion-state evidence, user confirmation, policy authorization, and execution permission remain independent gates.

## 6. Current implementation

- `content/adapters/chatgpt/message-reader.js` captures ordered text, code, link, image, table, and file metadata fragments.
- `extension/content-type-router.js` classifies each fragment and reports distinct formats and language subtypes.
- `extension/content-handler-registry.js` dispatches each segment to an isolated, non-executing handler and returns safe analysis metadata.
- `extension/language-code-analyzers.js` provides language-specific static structure summaries for Java, Python, PowerShell, JavaScript, and TypeScript. These summaries are not compiler or syntax-validation results.
- `host/clea_host/code_syntax_validator.py` adds Python AST, bounded PowerShell Parser API, and Node.js `--check` JavaScript syntax validation. It is currently a host-side library only; it is not automatically invoked by response capture or content handlers. TypeScript and Java syntax parsers remain unsupported until reviewed parser/compiler dependencies are selected.
- `extension/background.js` stores the original response, `content_analysis`, and `content_handler_results`; it does not parse a task envelope or create a task from the response.
- `sidebar/sidebar.js` displays the detected content formats beside each captured response.
- `tests/content-type-router.test.js` covers prose, Markdown, JSON, HTML, XML, language-labelled code, mixed fragments, segment order, bounds, and the no-execution rule.
- `tests/content-handler-registry.test.js` covers handler dispatch, metadata-only media/file/link processing, malformed JSON, unknown types, language-specific code summaries, and the no-execution rule.

## 7. Next implementation stages

1. Expand the reader's typed-fragment contract and document every supported DOM fragment shape.
2. Add reviewed TypeScript and Java parser/compiler tooling; keep each validator separately tested and never execute submitted source.
3. Add an explicit, user-initiated review path to request host-side syntax validation. Do not connect validation to automatic response capture.
4. Add mixed-response grouping and provenance links between handler outputs and source fragments.
5. Add per-handler tests, policy tests, and Firefox acceptance tests before enabling any local operation.
