// All network requests originate in the extension, not the page's origin.
const API = "http://127.0.0.1:8000";
const SITES = ["x.com", "twitter.com", "youtube.com", "bilibili.com", "zhihu.com", "tiktok.com", "reddit.com"];
const STRENGTHS = ["mild", "standard", "strict"];
function supportedSender(sender) {
  try {
    const url = new URL(sender.url);
    return url.protocol === "https:" && SITES.some(site => url.hostname === site || url.hostname.endsWith("." + site));
  } catch { return false; }
}
async function request(path, options, timeout) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeout);
  try {
    const response = await fetch(API + path, { ...options, signal: controller.signal });
    if (!response.ok) return null;
    return await response.json();
  } catch { return null; }
  finally { clearTimeout(timer); }
}
chrome.runtime.onMessage.addListener((message, sender, reply) => {
  if (sender.id !== chrome.runtime.id) return false;
  if (message?.type === "jingtu:health") {
    if (!sender.url?.startsWith(chrome.runtime.getURL(""))) return false;
    request("/health", {}, 3000).then(reply);
    return true;
  }
  if (message?.type !== "jingtu:classify" || !supportedSender(sender)) return false;
  const { text, strength } = message;
  if (typeof text !== "string" || !text.trim() || text.length > 500 || !STRENGTHS.includes(strength)) {
    reply(null); return false;
  }
  // Read the actual opt-in from extension storage, never trust webpage input.
  chrome.storage.sync.get(["enabled", "allowLLM"]).then(settings => {
    if (settings.enabled === false) return null;
    const allowLLM = settings.allowLLM === true;
    return request("/classify", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, strength, allow_llm: allowLLM })
    }, allowLLM ? 65000 : 8000);
  }).then(reply, () => reply(null));
  return true;
});
