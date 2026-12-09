// ChatGPT-specific selectors are isolated here so page changes can be fixed centrally.
// Current ChatGPT DOM: user messages expose data-accepted-prompt-id;
// assistant responses expose data-dil-response + data-dil-message-id.
globalThis.CLEA_CHATGPT_SELECTORS = {
  main: "main",
  userMessage: "[data-accepted-prompt-id]",
  assistantMessage: "[data-dil-response][data-dil-message-id]",
  message: "[data-accepted-prompt-id], [data-dil-response][data-dil-message-id]",
  composer: '#prompt-textarea, [contenteditable="true"]',
  stopButton: 'button[data-testid="stop-button"]',
  generatingIndicators: ['button[data-testid="stop-button"]']
};
