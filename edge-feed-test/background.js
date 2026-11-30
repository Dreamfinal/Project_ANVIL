// ANVIL ทดลองอ่านฟีด (test only, not wired to ANVIL yet).
// Opens each page in this Edge one at a time, reads what a person would see, and saves one .md report
// to Downloads/ANVIL-ทดลองอ่านฟีด/. It never clicks, types, logs in or answers a "verify you are human" page:
// a page like that is reported as blocked and left for a person.

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let running = false;

async function say(text) {
  await chrome.storage.local.set({ progress: text });
}

function waitLoaded(tabId, ms) {
  return new Promise((resolve) => {
    const done = (why) => { chrome.tabs.onUpdated.removeListener(on); clearTimeout(t); resolve(why); };
    const on = (id, info) => { if (id === tabId && info.status === "complete") done("complete"); };
    const t = setTimeout(() => done("timeout"), ms);
    chrome.tabs.onUpdated.addListener(on);
    chrome.tabs.get(tabId).then((tab) => { if (tab.status === "complete") done("complete"); }).catch(() => done("closed"));
  });
}

// runs inside the page: scroll a little so a feed loads its next posts
async function scrollSome() {
  for (let i = 0; i < 3; i++) {
    window.scrollBy(0, Math.round(window.innerHeight * 0.9));
    await new Promise((r) => setTimeout(r, 1500));
  }
  window.scrollTo(0, 0);
  return true;
}

// runs inside the page: what is on it (self-contained, no outside names)
function readPage() {
  const host = location.hostname.replace(/^www\./, "");
  const txt = (el) => (el && el.innerText ? el.innerText : "").replace(/[ \t]+\n/g, "\n").trim();
  const body = document.body ? document.body.innerText || "" : "";
  const head = (document.title + "\n" + body.slice(0, 3000)).toLowerCase();
  // only what a person would actually see counts: a page keeps hidden captcha parts for its login box
  // (Investing.com did, 29 Nov 2026: a false "captcha" on an article that read fine)
  const seen_ = (el) => { if (!el) return false; const b = el.getBoundingClientRect(); return b.width > 60 && b.height > 40 && getComputedStyle(el).visibility !== "hidden"; };
  const signs = [];
  if (/just a moment|verify you are human|checking your browser|attention required|performing security verification/.test(head)
      || [...document.querySelectorAll('#challenge-form, .cf-turnstile, iframe[src*="challenges.cloudflare.com"]')].some(seen_)) signs.push("cloudflare");
  if ([...document.querySelectorAll('iframe[src*="captcha"], iframe[src*="arkoselabs"], .g-recaptcha')].some(seen_)) signs.push("captcha");
  let kind = "generic", items = [], article = null, login = false;

  if (/(^|\.)(x|twitter)\.com$/.test(host)) {
    kind = "x";
    items = [...document.querySelectorAll('article[data-testid="tweet"]')].map((a) => ({
      time: (a.querySelector("time") || {}).dateTime || "",
      text: txt(a.querySelector('[data-testid="tweetText"]')),
      link: [...a.querySelectorAll('a[href*="/status/"]')].map((x) => x.href).find((h) => /\/status\/\d+$/.test(h)) || "",
    }));
    login = !!document.querySelector('a[href="/login"], [data-testid="loginButton"], [data-testid="login"]');
  } else if (/(^|\.)facebook\.com$/.test(host)) {
    kind = "facebook";
    const arts = [...document.querySelectorAll('div[role="article"]')].filter((a) => !a.parentElement.closest('div[role="article"]'));
    items = arts.map((a) => ({
      time: "",
      text: txt(a.querySelector('[data-ad-rendering-role="story_message"], [data-ad-preview="message"], [data-ad-comet-preview="message"]'))
        || txt(a).slice(0, 600),
      link: [...a.querySelectorAll("a[href]")].map((x) => x.href)
        .find((h) => /\/posts\/|story_fbid|\/permalink\/|\/videos\/|\/reel\//.test(h)) || "",
    }));
    login = !!document.querySelector('form[action*="login"] input[name="email"], input[name="email"][type="text"]');
  } else if (/(^|\.)investing\.com$/.test(host)) {
    const h1 = document.querySelector("h1");
    const ps = [...document.querySelectorAll('#article p, [class*="article_container"] p, [class*="articlePage"] p, article p')]
      .map(txt).filter((t) => t.length > 40);
    const uniq = [...new Set(ps)];
    if (h1 && uniq.length >= 2) {
      article = {
        headline: txt(h1),
        author: txt(document.querySelector('a[href*="/members/"], [class*="author"] a, [data-test*="author"]')),
        time: (document.querySelector("time") || {}).dateTime
          || ([...document.querySelectorAll("span, div")].map(txt)
                .find((t) => /^(Published|Updated)\b/i.test(t) && t.length < 120) || ""),
        paragraphs: uniq.slice(0, 6),
      };
    }
    kind = article ? "investing-article" : "investing-list";
    items = [...document.querySelectorAll("a[href]")]
      .filter((a) => /investing\.com\/news\/[^/?#]+\/[^/?#]+-\d+$/.test(a.href) && txt(a).length > 25)
      .map((a) => ({ time: ((a.closest("article, li") || a).querySelector("time") || {}).dateTime || "", text: txt(a), link: a.href }));
  }
  const seen = new Set();
  items = items.filter((i) => { const k = i.link || i.text; if (!k || seen.has(k)) return false; seen.add(k); return true; });
  return { url: location.href, title: document.title, kind, signs, login, article,
           count: items.length, items: items.slice(0, 15), sample: items.length || article ? "" : body.slice(0, 1500) };
}

function verdict(r) {
  if (!r) return "❌ อ่านไม่ได้";
  if (r.error) return `❌ ${r.error}`;
  if (r.signs.includes("cloudflare")) return "⛔ เจอหน้าตรวจของ Cloudflare (หยุด ไม่พยายามผ่าน)";
  if (r.signs.includes("captcha")) return "⛔ เจอ CAPTCHA (หยุด ไม่พยายามผ่าน)";
  if (r.article) return r.article.paragraphs.length >= 2 ? "✅ อ่านข่าวได้" : "⚠️ เจอข่าวแต่เนื้อไม่ครบ";
  if (r.count >= 3) return `✅ เห็นฟีด ${r.count} ชิ้น`;
  if (r.login) return `🔒 ต้องล็อกอินก่อน (เห็น ${r.count} ชิ้น)`;
  return `⚠️ ไม่เจอข่าวหรือโพสต์ (เห็น ${r.count} ชิ้น)`;
}

function report(started, results) {
  const out = [`# ANVIL ทดลองอ่านฟีด`, ``, `เริ่ม ${started.toLocaleString("th-TH")} · จบ ${new Date().toLocaleString("th-TH")}`, ``];
  out.push(`| หน้า | ผล |`, `|---|---|`);
  for (const r of results) out.push(`| ${r.asked} | ${verdict(r)} |`);
  for (const r of results) {
    out.push(``, `## ${r.asked}`, ``, `- ผล: ${verdict(r)}`);
    if (r.error) continue;
    out.push(`- ชื่อหน้า: ${r.title}`, `- ลิงก์ที่เปิดได้จริง: ${r.url}`, `- โหลด: ${r.loaded}`);
    if (r.article) {
      out.push(``, `### ${r.article.headline}`, ``, `ผู้เขียน: ${r.article.author || "-"} · เวลา: ${r.article.time || "-"}`, ``);
      r.article.paragraphs.forEach((p) => out.push(p, ``));
    }
    if (r.items.length) {
      out.push(``, `### รายการที่เห็น (${r.count} ชิ้น แสดง ${r.items.length})`, ``);
      r.items.forEach((i) => out.push(`- ${i.time ? `[${i.time}] ` : ""}${(i.text || "").replace(/\s+/g, " ").slice(0, 300)}${i.link ? ` (${i.link})` : ""}`));
    }
    if (r.sample) out.push(``, `### ข้อความต้นหน้า (ไม่เจอข่าวหรือโพสต์)`, ``, "```", r.sample, "```");
  }
  return out.join("\n") + "\n";
}

async function readOne(url, visible) {
  const tab = await chrome.tabs.create({ url, active: visible });
  try {
    const loaded = await waitLoaded(tab.id, 45000);
    await sleep(5000);  // a feed draws its posts after the page says it is loaded
    await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: scrollSome });
    await sleep(2000);
    const [res] = await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: readPage });
    return { asked: url, loaded, ...(res && res.result ? res.result : { error: "อ่านหน้าไม่ได้" }) };
  } catch (e) {
    return { asked: url, error: String(e && e.message ? e.message : e).slice(0, 300) };
  } finally {
    chrome.tabs.remove(tab.id).catch(() => {});
  }
}

async function run(urls, visible) {
  running = true;
  const started = new Date();
  const results = [];
  try {
    for (const [n, url] of urls.entries()) {
      await say(`กำลังเปิด ${n + 1}/${urls.length}: ${url}`);
      const r = await readOne(url, visible);
      results.push(r);
      await say(results.map((x) => `${verdict(x)} · ${x.asked}`).join("\n"));
      if (n < urls.length - 1) await sleep(4000);  // one page at a time, a pause between pages
    }
    const md = report(started, results);
    const z = (n) => String(n).padStart(2, "0");  // this PC's own clock, not UTC
    const stamp = `${started.getFullYear()}${z(started.getMonth() + 1)}${z(started.getDate())}-${z(started.getHours())}${z(started.getMinutes())}`;
    await chrome.storage.local.set({ lastReport: md, lastResults: results });
    await chrome.downloads.download({
      url: "data:text/markdown;charset=utf-8," + encodeURIComponent(md),
      filename: `ANVIL-ทดลองอ่านฟีด/ผล-${stamp}.md`, saveAs: false, conflictAction: "uniquify",
    });
    await say(results.map((x) => `${verdict(x)} · ${x.asked}`).join("\n") + `\n\nบันทึกแล้ว: ดาวน์โหลด/ANVIL-ทดลองอ่านฟีด/ผล-${stamp}.md`);
  } finally {
    running = false;
  }
}

chrome.runtime.onMessage.addListener((msg, _sender, reply) => {
  if (!msg || msg.cmd !== "run") { reply({ error: "ไม่รู้จักคำสั่ง" }); return; }
  if (running) { reply({ error: "กำลังทดสอบอยู่ รอให้รอบนี้จบก่อน" }); return; }
  if (!Array.isArray(msg.urls) || !msg.urls.length || typeof msg.visible !== "boolean") { reply({ error: "ค่าที่ส่งมาไม่ครบ" }); return; }
  run(msg.urls, msg.visible).catch((e) => say(`ล้มเหลว: ${e && e.message ? e.message : e}`));
  reply({ ok: true });
});
