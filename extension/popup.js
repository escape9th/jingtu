const enabled = document.getElementById("enabled");
const strength = document.getElementById("strength");
const allowLLM = document.getElementById("allowLLM");
const status = document.getElementById("status");
const save = document.getElementById("save");
chrome.storage.sync.get(["enabled", "strength", "allowLLM"], s => {
  enabled.checked = s.enabled !== false;
  strength.value = s.strength || "standard";
  allowLLM.checked = s.allowLLM === true;
  save.disabled = false;
});
chrome.runtime.sendMessage({type: "jingtu:health"}).then(health => {
  status.textContent = health?.ok ? (health.llm_enabled ? "本地服务在线 · 云端模型已配置（默认不用）" : "本地服务在线 · 纯离线规则") : "本地服务未启动 · 暂不折叠内容";
}, () => { status.textContent = "本地服务不可用"; });
save.onclick = async () => {
  await chrome.storage.sync.set({ enabled: enabled.checked, strength: strength.value, allowLLM: allowLLM.checked });
  window.close();
};
