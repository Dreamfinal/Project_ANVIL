"""แก้ตัวดึงหน้าเว็บที่ฝังในกติกา 5.3 (FT_B64) เรื่องตาราง · 15 ธ.ค. 2569 (คุณTop "แก้ตัวดึง ดูตัวอย่างจากเฝ้า 1")
1. รูปในช่องตาราง: ใส่คำบรรยายรูป (alt) เป็นข้อความของช่อง · หน้าราคา OR ใช้รูปโลโก้เป็นหัวคอลัมน์ ชื่อน้ำมันอยู่ใน alt
   ตัวเดิมไม่เก็บ alt ในตารางเลย (alt_lines ของกติกาเก็บเฉพาะคำยาว ≥20 ตัวไว้ท้ายหน้า) หัวจึงว่างทั้งแถว · นอกตารางคงเดิม (โลโก้ทั่วไปไม่ใช่เนื้อ)
2. ช่องผสาน (colspan / rowspan): เติมช่องว่างให้คอลัมน์ตรงกับหัว แบบเดียวกับ 1.4 ทำใบข่าว ของเฝ้า 1 · ตัวเดิมนับช่องผสานเป็นช่องเดียว เลขจึงเลื่อนไปอยู่ใต้หัวผิดช่อง
   ช่องที่ถูกผสานเป็นช่องว่าง ไม่คัดข้อความซ้ำ (คำยกต้องตรงตัวกับหน้า ห้ามมีข้อความที่หน้าไม่ได้เขียนตรงนั้น)
แถวที่มีช่องจริงช่องเดียวยังเป็นกรอบจัดหน้าเหมือนเดิม (นับช่องจริง ไม่นับช่องที่เติม)"""
import base64, hashlib, re, zlib  # noqa: E401


def swap(s: str, old: str, new: str) -> str:
    assert s.count(old) == 1, (s.count(old), old[:80])
    return s.replace(old, new)


def patch(src: str) -> str:
    s = src.replace("\r\n", "\n")
    s = swap(s, '''        self.rows = []   # แถวที่เปิดอยู่: [ชิ้นข้อความ, มีตารางซ้อน, ระดับตาราง]
''', '''        self.rows = []   # แถวที่เปิดอยู่: [ชิ้นข้อความ, มีตารางซ้อน, ระดับตาราง, คอลัมน์ถัดไป, ช่องว่างที่ต้องเติม (colspan), จำนวนช่องจริง]
        self.spans = []  # ต่อตารางที่เปิดอยู่: {คอลัมน์: จำนวนแถวที่ rowspan ยังคลุม}
''')
    s = swap(s, '''    def close_row(self):
        parts, layout, _ = self.rows.pop()
        text = "".join(parts)
        if not layout and parts.count(" | ") <= 1:''', '''    def cells(self):
        """แถวที่เปิดอยู่ของตารางชั้นในสุด หรือ None (ช่องนอกแถว / ในตารางซ้อนที่ไม่มี tr)"""
        return self.rows[-1] if self.rows and self.rows[-1][2] == self.depth and self.spans else None

    def close_row(self):
        row = self.rows.pop()
        parts, layout, depth, real = row[0], row[1], row[2], row[5]
        parts.extend([" | "] * row[4])  # colspan ของช่องสุดท้าย
        if self.spans and depth == self.depth:  # แถวนี้จบ: rowspan ที่คลุมอยู่ลดลงหนึ่งแถว
            self.spans[-1] = {c: n - 1 for c, n in self.spans[-1].items() if n > 1}
        text = "".join(parts)
        if not layout and real <= 1:''')
    s = swap(s, '''            self.depth += 1
        if tag == "tr":
            while self.rows and self.rows[-1][2] >= self.depth:  # แถวก่อนหน้าไม่มีแท็กปิด
                self.close_row()
            self.rows.append([[], False, self.depth])
            return''', '''            self.depth += 1
            self.spans.append({})
        if tag == "tr":
            while self.rows and self.rows[-1][2] >= self.depth:  # แถวก่อนหน้าไม่มีแท็กปิด
                self.close_row()
            self.rows.append([[], False, self.depth, 0, 0, 0])
            return''')
    s = swap(s, '''        if tag in ("td", "th"):
            self.emit(" | ")
''', '''        if tag in ("td", "th"):
            row = self.cells()
            if row is None:
                self.emit(" | ")
            else:
                cover = self.spans[-1]
                row[0].extend([" | "] * row[4])  # ช่องที่ colspan ของช่องก่อนหน้าคลุม
                row[3], row[4] = row[3] + row[4], 0
                while cover.get(row[3], 0) > 0:  # ช่องที่ rowspan ของแถวบนคลุม
                    row[0].append(" | ")
                    row[3] += 1
                row[0].append(" | ")
                a = dict(attrs)
                n = lambda k: max(1, min(50, int(a[k]))) if str(a.get(k) or "").strip().isdigit() else 1  # noqa: E731
                if n("rowspan") > 1:
                    for k in range(n("colspan")):
                        cover[row[3] + k] = n("rowspan")
                row[3], row[4], row[5] = row[3] + 1, n("colspan") - 1, row[5] + 1
        if tag == "img" and not self.skip and self.cells() is not None and self.cells()[5]:
            alt = " ".join(str(dict(attrs).get("alt") or "").split())
            if alt:  # รูปในช่องตาราง เช่น โลโก้ที่เป็นหัวคอลัมน์ · ชื่ออยู่ใน alt เท่านั้น
                self.emit(f" {alt} ")
''')
    s = swap(s, '''            while self.rows and self.rows[-1][2] >= self.depth:
                self.close_row()
            self.depth -= 1''', '''            while self.rows and self.rows[-1][2] >= self.depth:
                self.close_row()
            self.depth -= 1
            if self.spans:
                self.spans.pop()''')
    # เส้นใต้หัวตาราง: นับช่องจากเครื่องหมาย | (ช่องว่างติดกันทำให้ " | " ซ้อนกัน นับแบบเดิมได้น้อยกว่าจริง)
    s = swap(s, '''out.append("|" + "---|" * (ln.count(" | ") + 1))''', '''out.append("|" + "---|" * (ln.count("|")))''')
    return s


def rebuild(rules: str) -> str:
    """กติกาที่มี FT_B64/FT_SHA → กติกาที่ฝังตัวดึงที่แก้แล้ว"""
    m = re.search(r'FT_B64 = "([^"]+)"', rules)
    old = zlib.decompress(base64.b64decode(m[1])).decode("utf-8")
    assert hashlib.sha256(old.encode("utf-8")).hexdigest() == re.search(r'FT_SHA = "([0-9a-f]+)"', rules)[1]
    new = patch(old)
    compile(new, "fetch_text", "exec")
    rules = rules.replace(m[1], base64.b64encode(zlib.compress(new.encode("utf-8"), 9)).decode("ascii"))
    return re.sub(r'FT_SHA = "[0-9a-f]+"', f'FT_SHA = "{hashlib.sha256(new.encode("utf-8")).hexdigest()}"', rules, count=1)
