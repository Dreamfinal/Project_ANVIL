// The popup only asks; the work runs in background.js (the popup closes when Edge loses focus)
const DEFAULT_URLS = [
  "https://www.investing.com/news/stock-market-news/asian-stocks-rise-as-tech-rebound-easing-us-trade-concerns-lift-sentiment-5052839",
  "https://www.investing.com/news/stock-market-news",
  "https://www.facebook.com/investingcom",
  "https://x.com/Investingcom",
];
const $ = (id) => document.getElementById(id);

async function show() {
  const { progress } = await chrome.storage.local.get("progress");
  $("status").textContent = progress || "ยังไม่ได้เริ่ม";
}

(async () => {
  const { urls, visible } = await chrome.storage.local.get(["urls", "visible"]);
  $("urls").value = (urls && urls.length ? urls : DEFAULT_URLS).join("\n");
  $("visible").checked = visible === true;
  await show();
})();

chrome.storage.onChanged.addListener(show);

$("go").addEventListener("click", async () => {
  const urls = $("urls").value.split("\n").map((s) => s.trim()).filter(Boolean);
  const bad = urls.filter((u) => !/^https:\/\//i.test(u));
  if (!urls.length || bad.length) {
    $("status").textContent = bad.length ? `ลิงก์ต้องขึ้นต้นด้วย https:// : ${bad[0]}` : "ยังไม่มีลิงก์";
    return;
  }
  const visible = $("visible").checked;
  await chrome.storage.local.set({ urls, visible });
  const r = await chrome.runtime.sendMessage({ cmd: "run", urls, visible });
  if (r && r.error) $("status").textContent = r.error;
});
