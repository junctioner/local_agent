# M2.1 protocol detection and validation test plan

## Automated/static checks
- [ ] Manifest is valid JSON and loads `extension/protocol-parser.js` before `extension/background.js`.
- [ ] Parser has no execution, filesystem, download, Native Messaging, or network calls.
- [ ] Only assistant response text segments are scanned.
- [ ] A response with no exact CLEA markers creates no protocol task.
- [ ] A valid marked CLEA 1.0 JSON block is stored with status `validated`.
- [ ] Ordinary JSON and code fences without the exact marker pair are ignored.
- [ ] Missing end marker, malformed JSON, missing required fields, unknown fields, unsupported version, invalid task ID, executor, action, or parameters are rejected.
- [ ] Multiple marked blocks in one response are handled independently.
- [ ] Repeated response updates upsert the same candidate instead of creating duplicates.
- [ ] Protocol candidates are stored separately from `clea.responses`.
- [ ] No validated candidate is executed or sent to a Native Host.

## Firefox manual checks
1. Reload CLEA from `about:debugging`.
2. Open ChatGPT and ask for a normal explanation containing ordinary JSON; verify no protocol candidate appears.
3. Ask ChatGPT to include a CLEA marked task block using the protocol format in `docs/PROTOCOL.md`.
4. Verify the sidebar shows a validated candidate with the title and task ID, explicitly labeled as not executed.
5. Test a malformed marked block and verify it is labeled rejected with a reason.
6. Reload the sidebar and verify protocol candidates remain stored.

## Safety boundary
M2.1 performs parsing and structural validation only. It does not authorize actions, ask for approval, connect to Native Messaging, or execute any command. A `validated` status means only that the envelope passed the current structural checks.
