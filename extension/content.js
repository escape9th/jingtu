// Only inspect comment/post containers on supported sites. Do not inspect form fields or page text.
const SELECTORS = {
  "x.com": "article [data-testid='tweetText']",
  "twitter.com": "article [data-testid='tweetText']",
  "youtube.com": "ytd-comment-thread-renderer #content-text, ytd-comment-view-model #content-text",
  "bilibili.com": ".reply-content, .comment-content",
  "zhihu.com": ".reply-content, .CommentContent",
  "tiktok.com": "[data-e2e='comment']",
  "reddit.com": "[data-testid='post-content'], [data-testid='comment']"
};
const host = Object.keys(SELECTORS).find(site => location.hostname === site || location.hostname.endsWith("." + site));
const MAX_IN_FLIGHT = 3;
const RETRY_MS = 5000;
let settings = { enabled: false, strength: "standard", allowLLM: false };
let generation = 0, inFlight = 0, retryAfter = 0, timer;
const records = new Map();

function restore(el, record) {
  el.classList.remove("jingtu-filtered");
  record?.button?.remove();
  if (record) delete record.button;
}
function filter(el, record) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "jingtu-reveal";
  button.textContent = "净土 · 疑似负面内容（点击查看）";
  button.addEventListener("click", event => {
    event.preventDefault(); event.stopPropagation();
    restore(el, record);
    record.status = "revealed";
  });
  el.before(button);
  record.button = button;
  el.classList.add("jingtu-filtered");
}
function schedule(delay = 150) {
  if (timer !== undefined) return;
  timer = setTimeout(() => { timer = undefined; scan(); }, delay);
}
function startClassification(el, text, record) {
  const currentGeneration = generation;
  inFlight++;
  record.status = "pending";
  Promise.resolve().then(() => chrome.runtime.sendMessage({
    type: "jingtu:classify", text, strength: settings.strength
  })).then(result => {
    if (generation !== currentGeneration || records.get(el) !== record || !el.isConnected) return;
    if ((el.textContent || "").trim() !== text) {
      restore(el, record); records.delete(el); return;
    }
    if (!result || typeof result.blocked !== "boolean") {
      record.status = "retry";
      retryAfter = Date.now() + RETRY_MS;
      return;
    }
    record.status = result.blocked ? "blocked" : "clear";
    if (result.blocked) filter(el, record);
  }).catch(() => {
    if (generation === currentGeneration && records.get(el) === record) {
      record.status = "retry"; retryAfter = Date.now() + RETRY_MS;
    }
  }).finally(() => { inFlight--; schedule(); });
}
function scan() {
  for (const [el, record] of records) {
    if (!el.isConnected) { restore(el, record); records.delete(el); }
  }
  if (!settings.enabled || !host) return;
  for (const el of document.querySelectorAll(SELECTORS[host])) {
    if (el.matches("input, textarea, [contenteditable]") || el.closest("[contenteditable='true']")) continue;
    const text = (el.textContent || "").trim();
    let record = records.get(el);
    if (record && record.text !== text) { restore(el, record); records.delete(el); record = undefined; }
    if (!text || text.length > 500) continue;
    if (record?.status === "blocked" && !record.button?.isConnected) filter(el, record);
    if (record && record.status !== "retry") continue;
    if (inFlight >= MAX_IN_FLIGHT || Date.now() < retryAfter) continue;
    record = { text }; records.set(el, record);
    startClassification(el, text, record);
  }
}
function applySettings(values) {
  const next = { enabled: values.enabled !== false, strength: ["mild", "standard", "strict"].includes(values.strength) ? values.strength : "standard", allowLLM: values.allowLLM === true };
  if (JSON.stringify(next) === JSON.stringify(settings)) return;
  settings = next; generation++; retryAfter = 0;
  for (const [el, record] of records) restore(el, record);
  records.clear(); schedule(0);
}
function readSettings() { chrome.storage.sync.get(["enabled", "strength", "allowLLM"], applySettings); }
chrome.storage.onChanged.addListener((_, area) => { if (area === "sync") readSettings(); });
new MutationObserver(() => schedule()).observe(document.body, { childList: true, subtree: true, characterData: true });
setInterval(() => schedule(0), 2000);  // Recover when the local service starts later.
readSettings();
