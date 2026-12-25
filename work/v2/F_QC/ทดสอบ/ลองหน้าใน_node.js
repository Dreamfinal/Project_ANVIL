// ลองสคริปต์ของหน้าผลตรวจ QC ใน node ด้วย DOM ปลอม (ไม่ใช้เบราว์เซอร์ ไม่ต่อเน็ต)
// ใช้: node ลองหน้าใน_node.js <หน้าอ่าน QC.html> <QC-….html> [QC-….html …]
// 1) เปิดรีพอทเดี่ยวแต่ละไฟล์ (ข้อมูลฝังในหน้า) · 2) เปิดหน้าอ่านของ 🔗 โดยปลอม ./pieces และ ./files/<sha> ให้ตอบไฟล์ QC ทั้งหมด
const fs = require('fs'), crypto = require('crypto');
const [reader, ...pages] = process.argv.slice(2);
const NEWS = (require('path').basename(pages[0]).match(/^QC-([0-9a-f]{10})-/) || [])[1];  // รหัสข่าวจากชื่อไฟล์หน้า QC

class Node_ {
  constructor(tag) { this.tagName = tag; this.children = []; this.attrs = {}; this._text = ''; this.hidden = false; this.className = ''; }
  append(...xs) { for (const x of xs.flat(Infinity)) this.children.push(typeof x === 'string' ? Object.assign(new Node_('#text'), { _text: x }) : x); }
  replaceChildren(...xs) { this.children = []; this.append(...xs); }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  set textContent(v) { this.children = []; this._text = String(v); }
  get textContent() { return this._text + this.children.map(c => c.textContent).join(''); }
  focus() {}
  all() { return [this, ...this.children.flatMap(c => c.all())]; }
}
global.Node = Node_;

async function open(file, files) {
  const html = fs.readFileSync(file, 'utf8');
  const data = html.match(/<script id="data" type="application\/json">([\s\S]*?)<\/script>/)[1];
  const script = html.match(/<script>\r?\n([\s\S]*?)<\/script>/)[1];
  const ids = { app: new Node_('main'), hdr: new Node_('span'), pickwrap: new Node_('span'), pick: new Node_('select'),
    viewer: new Node_('div'), vtitle: new Node_('b'), vbody: new Node_('pre'), vclose: new Node_('button'),
    data: Object.assign(new Node_('script'), { _text: data }) };
  ids.pickwrap.hidden = true;
  global.document = { getElementById: id => ids[id], createElement: tag => new Node_(tag) };
  global.addEventListener = () => {};
  global.location = { pathname: '/read/รหัสทดสอบ' };
  global.fetch = async url => {
    if (url.endsWith('/pieces')) return { ok: true, json: async () => ({ pieces: files.map(f => ({ at: '2026-12-04T05:00:00', items: [{ name: NEWS + '/' + f.name, sha256: f.sha }] })), more: false }) };
    const f = files.find(x => url.endsWith('/files/' + x.sha));
    return f ? { ok: true, text: async () => f.body } : { ok: false };
  };
  await eval(script);  // สคริปต์ของหน้าเป็น (async () => {…})() : eval คืน promise ของมัน
  return ids.app;
}

(async () => {
  let bad = 0;
  const check = (ok, what) => { console.log((ok ? 'ผ่าน ' : 'ไม่ผ่าน ') + what); if (!ok) bad++; };
  const files = pages.map(p => { const body = fs.readFileSync(p, 'utf8'); return { name: require('path').basename(p), body, sha: crypto.createHash('sha256').update(body).digest('hex') }; });
  for (const f of files) {
    const app = await open(pages[files.indexOf(f)], []);
    const t = app.textContent;
    check(t.includes('คะแนน QC') && t.includes('ขั้นบนเส้นทาง') && t.includes('🧭 เส้นทางของชิ้น'), `รีพอทเดี่ยว ${f.name}: มีคะแนน ขั้น และเส้นทาง`);
    check(app.all().filter(n => n.attrs.role === 'tab').length === 1, `รีพอทเดี่ยว ${f.name}: แท็บเดียว`);
  }
  const app = await open(reader, files);
  const t = app.textContent, tabs = app.all().filter(n => n.attrs.role === 'tab');
  check(NEWS && t.includes('ข่าว ' + NEWS) && t.includes(`${files.length} สาย`), `หน้าอ่าน 🔗: รวม ${files.length} ไฟล์เป็นข่าวเดียว`);
  check(tabs.length === files.length, `หน้าอ่าน 🔗: แท็บต่อสาย ${tabs.length}`);
  check(tabs[0].textContent.startsWith('v2'), 'หน้าอ่าน 🔗: แท็บ v2 อยู่หน้าสุด');
  const rows = app.all().filter(n => n.tagName === 'tr');
  check(rows.length >= files.length + 1, 'หน้าอ่าน 🔗: ตารางเทียบมีแถวครบทุกสาย');
  console.log('แท็บ:', tabs.map(x => x.textContent).join(' | '));
  console.log('ตารางเทียบ:', rows.slice(0, files.length + 1).map(r => r.children.map(c => c.textContent.replace(/\s+/g, ' ').slice(0, 40)).join(' ¦ ')).join('\n'));
  console.log(bad ? `ไม่ผ่าน ${bad} ข้อ` : 'ผ่านทั้งหมด');
  process.exit(bad ? 1 : 0);
})().catch(e => { console.log('ไม่ผ่าน: สคริปต์ของหน้าพัง', e && e.stack); process.exit(1); });
