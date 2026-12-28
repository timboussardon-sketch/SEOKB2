chrome.runtime.onMessage.addListener((message) => {
  if (message.cible !== "son") return;
  new Audio(`sons/${message.type}.wav`).play().catch((e) => console.error("son", message.type, e));
});
