// ChatGPT-specific selectors are isolated here so page changes can be fixed centrally.
globalThis.CLEA_CHATGPT_SELECTORS = {
  message: '[data-message-author-role]',
  main: 'main',
  composer: '#prompt-textarea, [contenteditable="true"]',
  stopButton: 'button[data-testid="stop-button"]',
  generatingIndicators: ['button[data-testid="stop-button"]']
};
