"""ตัวอ่านชิ้นงานของกล่องโปรแกรม (ไม่ใช้ AI) ในกรุ๊ป 5 · กิ่ง v2 (ชุด D · 4 ธ.ค. 2569) · ใช้คู่กับ ดึงราคา.py และ รวมผลกิ่ง.py
ANVIL วางชิ้นงานหนึ่งข่าวไว้ใน in/<ช่องรับ>/ (ไฟล์ตามโครงโฟลเดอร์ <รหัสข่าว>/ เดิม) และบอกโฟลเดอร์ใน ports.json
กล่องส่งต่อทุกไฟล์ที่ได้รับตรงทุกไบต์ (คัดลอกไฟล์) แล้วเพิ่มไฟล์ของตัวเองในโฟลเดอร์ <รหัสข่าว>/ ของช่องส่ง (กติกากลางข้อ 2)
รหัสข่าวอ่านจากช่อง "ข่าว" ใน _คัดข่าว-<รหัสข่าว>.json ของเฝ้า 1 ที่เดียว (สัญญาไฟล์ กติกากลางข้อ 1 · ข่าวมาจากเว็บไหนก็ได้)
ไม่คิดรหัสเองและไม่แกะรหัสจากชื่อไฟล์หรือลิงก์ · ชื่อไฟล์ใช้แค่ตรวจว่าตรงกับรหัสในไฟล์"""
import json
import re
import shutil
from pathlib import Path

ID_RE = r"[0-9a-f]{10}"  # รูปของรหัสข่าว (สัญญาไฟล์ กติกากลางข้อ 1) ใช้ตรวจค่าที่อ่านมาเท่านั้น


class Broken(Exception):
    """งานพัง: ANVIL ส่งชิ้นงานไปทางงานพังของกล่อง (พักงานของกรุ๊ป) พร้อมข้อความนี้"""


def read_json(p: Path):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


class Piece:
    def __init__(self) -> None:
        self.ports = read_json("ports.json")
        ins = list(self.ports["inputs"].values())
        if len(ins) != 1:
            raise Broken(f"กล่องนี้ต้องมีช่องรับช่องเดียว (ได้ {len(ins)})")
        self.root = Path(ins[0])
        files = [f for f in sorted(self.root.rglob("*")) if f.is_file() and not f.name.endswith(".values.json")]
        self.files = [f for f in files if not self._folder_note(f)]
        outer = [f for f in self.files if not self.rel(f).startswith(("ข้อเสนอเดิม/", "แนบจากงานก่อน/"))]
        picks = [f for f in outer if f.name.startswith("_คัดข่าว-") and f.name.endswith(".json")]
        if not picks:
            raise Broken("ชิ้นงานไม่มี _คัดข่าว-<รหัสข่าว>.json ของเฝ้า 1 (รหัสข่าวอ่านจากไฟล์นี้ที่เดียว)")
        ids = set()
        for f in picks:
            try:
                d = read_json(f)
            except ValueError:
                raise Broken(f"{self.rel(f)} ไม่ใช่ JSON ที่อ่านได้") from None
            k = d.get("ข่าว") if isinstance(d, dict) else None
            if not isinstance(k, str) or not re.fullmatch(ID_RE, k):
                raise Broken(f"{self.rel(f)}: ช่อง ข่าว ต้องเป็นรหัสข่าว 10 ตัวอักษร 0-9 a-f ที่เฝ้า 1 คิดให้ (ได้ {k!r})")
            if f.name != f"_คัดข่าว-{k}.json":
                raise Broken(f"{self.rel(f)}: ชื่อไฟล์ไม่ตรงกับรหัสข่าวในไฟล์ ({k})")
            ids.add(k)
        if len(ids) != 1:
            raise Broken(f"ขาเข้าต้องเป็นข่าวเดียว (เจอรหัสข่าว {', '.join(sorted(ids))})")
        self.code = ids.pop()
        others = [self.rel(f) for f in outer if f.name.startswith(("ข่าวต้นทาง-", "ใบงาน-", "ผลเจาะ-"))
                  and f.name not in (f"ข่าวต้นทาง-{self.code}.md", f"ใบงาน-{self.code}.md", f"ผลเจาะ-{self.code}.md")]
        if others:
            raise Broken(f"ขาเข้าต้องเป็นข่าวเดียว (รหัสข่าว {self.code} แต่มีไฟล์ {', '.join(others[:5])})")

    def _folder_note(self, f: Path) -> bool:
        """ป้ายโฟลเดอร์ที่ ANVIL ใส่เอง (_data-N.json บนสุด) ไม่ใช่ไฟล์ของชิ้นงาน"""
        if not re.fullmatch(r"_data(-\d+b?)?\.json", f.name) or f.parent != self.root:
            return False
        try:
            d = read_json(f)
        except ValueError:
            return False
        return isinstance(d, dict) and set(d) <= {"folder", "values"}

    def rel(self, f: Path) -> str:
        return f.relative_to(self.root).as_posix()

    def find(self, name: str):
        got = [f for f in self.files if f.name == name and not self.rel(f).startswith(("ข้อเสนอเดิม/", "แนบจากงานก่อน/"))]
        return min(got, key=lambda f: (self.rel(f).count("/"), len(self.rel(f)))) if got else None

    def json_of(self, name: str):
        f = self.find(name)
        if f is None:
            return None
        try:
            return read_json(f)
        except ValueError:
            raise Broken(f"{name} ไม่ใช่ JSON ที่อ่านได้") from None

    def send(self, port: str, mine: dict) -> None:
        """ส่งทุกไฟล์ที่ได้รับ (คัดลอกตรงทุกไบต์) + ไฟล์ของกล่องนี้ {ชื่อในชิ้นงาน: ข้อความ | ออบเจกต์ JSON}
        ไฟล์เก่าที่ชื่อชนกับไฟล์ของกล่องนี้ ย้ายไป แนบจากงานก่อน/ ไม่ทับ"""
        out = Path(self.ports["outputs"][port]) / self.code
        for f in self.files:
            name = self.rel(f)
            if name in mine:
                p = Path(name)
                name = f"แนบจากงานก่อน/{p.stem}-ฉบับก่อนหน้า{p.suffix}"
            dest = out / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, dest)
        for name, body in mine.items():
            dest = out / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            text = body if isinstance(body, str) else json.dumps(body, ensure_ascii=False, indent=2) + "\n"
            dest.write_bytes(text.encode("utf-8"))


def one_line(s) -> str:
    return " ".join(str(s or "").split())


def cell(s) -> str:
    return one_line(s).replace("|", "/")
