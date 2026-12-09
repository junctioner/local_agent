# M1 test plan

## Automated/static checks

- [ ] Parse manifest.json as valid JSON.
- [ ] Confirm every script and sidebar resource referenced by manifest.json exists.
- [ ] Run JavaScript syntax checks for all extension scripts.
- [ ] Confirm no Native Messaging permission or host connection is present in M1.
- [ ] Confirm no command execution, download, or send-message implementation exists.
- [ ] Validate the current ChatGPT DOM fixture: one outer user message is captured once (not its nested presentation node), and one assistant response is captured once.
- [ ] Validate stable IDs: user uses data-accepted-prompt-id; assistant uses data-dil-message-id.
- [ ] Validate content changes update the same response_id rather than creating a new record.

## Firefox manual checks

1. Load manifest.json through about:debugging.
2. Open a ChatGPT conversation and open the CLEA sidebar.
3. Verify user and assistant messages appear once; nested user presentation nodes must not create duplicates.
4. Observe an assistant response while it streams; verify its existing record updates rather than creating a new record per text chunk.
5. Verify code, links, images, visible file metadata, and tables appear as captured content.
6. Navigate to another conversation and verify records remain distinguishable.
7. Reload the page and verify records remain in browser local storage.
8. Confirm no file is downloaded and no page content is executed or sent.

## Known test limitation

The synthetic current-DOM fixture documents the observed ChatGPT structure. Automated browser DOM tests and a live Firefox/ChatGPT end-to-end run have not yet been executed. ChatGPT DOM selectors must be rechecked if the live page structure changes.


## M1.2 attachment metadata checks

- [ ] Confirm attachment-like DOM nodes are captured as `type: "file"`.
- [ ] Confirm filename, HTTP(S)/blob URL, MIME type, byte size, and attachment ID are captured only when exposed by the page.
- [ ] Confirm duplicate representations of the same attachment are deduplicated within one message.
- [ ] Confirm ordinary links are not misclassified as files.
- [ ] Confirm missing metadata remains null and is not guessed.
- [ ] Confirm every discovered attachment remains `metadata_only`; no download is initiated.
- [ ] Confirm attachment records remain associated with the source response and conversation.
- [ ] Confirm the sidebar displays attachment name and any available URL.
