# M1 test plan

## Automated/static checks

- [ ] Parse manifest.json as valid JSON.
- [ ] Confirm every script and sidebar resource referenced by manifest.json exists.
- [ ] Run JavaScript syntax checks for all extension scripts.
- [ ] Confirm no Native Messaging permission or host connection is present in M1.
- [ ] Confirm no command execution, download, or send-message implementation exists.

## Firefox manual checks

1. Load manifest.json through about:debugging.
2. Open a ChatGPT conversation and open the CLEA sidebar.
3. Verify user and assistant messages appear once.
4. Observe an assistant response while it streams; verify its existing record updates rather than creating a new record per text chunk.
5. Verify code, links, images, visible file metadata, and tables appear as captured content.
6. Navigate to another conversation and verify records remain distinguishable.
7. Reload the page and verify records remain in browser local storage.
8. Confirm no file is downloaded and no page content is executed or sent.

## Known test limitation

A static fixture is included, but automated DOM tests and a live Firefox/ChatGPT end-to-end run have not yet been executed. ChatGPT DOM selectors must be validated against the live page before M1 can be declared complete.
