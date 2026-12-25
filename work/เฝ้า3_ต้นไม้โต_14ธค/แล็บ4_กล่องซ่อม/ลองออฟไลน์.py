"""0 token · เดินคำตอบเก่าของแล็บ 1–2 ผ่าน 5.3 ซ่อม → 5.3ข → 5.6 ตัวจริง
  คำตอบของ 5.3ข: แปลงจากผลซ่อมแล็บ 3 (3 งาน) · งานอื่นใส่คำตอบปลอมว่าซ่อมไม่ได้ · แล้วลองคำตอบปลอมที่ต้องถูกกัน"""
import json, re, shutil, subprocess, sys, copy, unicodedata, importlib.util  # noqa: E401
from pathlib import Path
H = Path(__file__).resolve().parent
R3 = H.parent / "แล็บ3_ซ่อม"
s = importlib.util.spec_from_file_location("walk", R3 / "เดินซ้ำ.py")
W = importlib.util.module_from_spec(s); s.loader.exec_module(W)
W.OUT = H / "ออฟไลน์/53"
TMP = H / "ออฟไลน์"
rule53 = W.rules(H / "ใหม่/53.rules.py", "แล็บ4")
R5B = H / "ใหม่/53ข.rules.py"


def sh(args, d):
    r = subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=d, capture_output=True, timeout=300)
    return (r.stdout + r.stderr).decode("utf-8", "replace"), r.returncode


def lay(res: dict, src: Path, dst: Path, code: str):
    """ผลของกติกา → โฟลเดอร์งานของกล่องถัดไป (แบบที่ ANVIL วาง: in/รับ/<ไฟล์ตามโครงเดิม>)"""
    shutil.rmtree(dst, ignore_errors=True)
    root = dst / "in/รับ"
    names = []
    for f in res["files"]:
        assert f["name"].startswith(code + "/"), f["name"]
        p = root / f["name"][len(code) + 1:]
        assert f["name"] not in names, "ชื่อไฟล์ซ้ำ " + f["name"]
        names.append(f["name"])
        p.parent.mkdir(parents=True, exist_ok=True)
        if "from" in f:
            shutil.copy(src / f["from"], p)
        else:
            p.write_text(f["text"] if "text" in f else json.dumps(f["json"], ensure_ascii=False), encoding="utf-8")
    (root / "_data-1.json").write_text(json.dumps({"folder": code}), encoding="utf-8")
    info = json.loads((src / "_form_job.json").read_text(encoding="utf-8-sig"))
    info.update({"inputs": [p.relative_to(dst).as_posix() for p in sorted(root.rglob("*")) if p.is_file()], "attempt": 1})
    info["capabilities"]["form_before_result"] = True
    (dst / "_form_job.json").write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
    (dst / "ports.json").write_text(json.dumps({"inputs": {"p_in": str(root)}, "outputs": {"รวมผลกิ่ง": str(dst / "out/รวมผลกิ่ง")}}, ensure_ascii=False), encoding="utf-8")


def facts(d: Path) -> dict:
    p = next((d / "in/รับ").glob("_ข้อเท็จจริงกิ่ง-*.json"))
    return json.loads(p.read_text(encoding="utf-8"))


def five6(d: Path) -> dict:
    out, rc = sh([H / "กล่อง56/รวมผลกิ่ง.py"], d)
    assert rc == 0, out[-800:]
    p = next((d / "out").rglob("_รวมผลกิ่ง-*.json"))
    return json.loads(p.read_text(encoding="utf-8"))


good = lambda doc: {f["รหัส"]: f for f in doc["ข้อเท็จจริง"] if f["ตรวจคำยก"] == "ตรง"}  # noqa: E731
old_fix = json.loads((R3 / "ผลซ่อมรายข้อ.json").read_text(encoding="utf-8"))
no = lambda h: {"รหัส": h["รหัส"], "คำยกใหม่": "ไม่มี", "ส่วนที่คำยกไม่ได้บอก": [], "ผู้พูดหรือผู้ออกข้อมูล": "ไม่มี", "ชื่อสื่อข่าวในข้อความเดิม": "ไม่มี", "ข้อความใหม่": "ไม่มี"}  # noqa: E731


def run5b(src: Path, code: str, res: dict, name: str, replies):
    d = TMP / "53ข" / name
    lay(res, src, d, code)
    before = facts(d)
    out, rc = sh([R5B, "before", d], d)
    b = json.loads((d / "_form_before.json").read_text(encoding="utf-8"))
    if "result" in b:
        n = TMP / "56" / name
        lay(b["result"], d, n, code)
        assert facts(n) == before
        return d, before, facts(n), five6(n), "ผ่านเลย ไม่เรียก AI"
    assert "error" not in b, b
    (d / "_prompt.txt").write_text(b["prompt"], encoding="utf-8")
    sheet = json.loads(next((d / "in/รับ").glob("_รอซ่อมกิ่ง-*.json")).read_text(encoding="utf-8"))
    (d / "_form_answer.json").write_text(json.dumps({"port": "ผลกิ่ง", "record": {"แถว": replies(sheet["รอซ่อม"])}}, ensure_ascii=False), encoding="utf-8")
    out, rc = sh([R5B, "after", d], d)
    r = json.loads((d / "_form_result.json").read_text(encoding="utf-8")) if (d / "_form_result.json").exists() else {"error": out[-900:]}
    assert "error" not in r, r
    n = TMP / "56" / name
    lay(r, d, n, code)
    return d, before, facts(n), five6(n), out.strip()


if __name__ == "__main__":
    tot = [0, 0]
    for k in ("แล็บ1", "แล็บ2"):
        for j in sorted((H.parent / k / "งาน").glob("*/_form_answer.json")):
            j = j.parent
            d, o = W.run((j, rule53, "ซ่อม", int(j.name[-1])))
            o3 = json.loads((R3 / "เดินซ้ำ/ซ่อม" / f"{k[:4]}_{j.name}" / "ผล.json").read_text(encoding="utf-8")) if (R3 / "เดินซ้ำ/ซ่อม" / f"{k[:4]}_{j.name}" / "ผล.json").exists() else None
            if "สั่งใหม่" in o or "พัง" in o:
                print(j.name, "สั่งใหม่/พัง", str(o)[:200], "· แล็บ 3", "สั่งใหม่" if o3 is None else "ไม่ตรง!!")
                continue
            same = o3 and o["_ข้อเท็จจริงกิ่ง"] == o3["_ข้อเท็จจริงกิ่ง"]
            res = json.loads((d / "_form_result.json").read_text(encoding="utf-8"))
            code = o["_ข้อเท็จจริงกิ่ง"]["ข่าว"]
            fx = {x["รหัส"]: x for x in old_fix.get(f"{k[:4]}_{j.name}", [])}

            def replies(sheet, fx=fx):
                out = []
                for h in sheet:
                    x = fx.get(h["รหัส"])
                    if not x or h["ซ่อมด้วย"] == "ขยายคำยก":
                        out.append(no(h)); continue
                    a = x["ตอบ"]
                    out.append({"รหัส": h["รหัส"], "คำยกใหม่": a["คำยกใหม่"] or h["คำยก"], "ส่วนที่คำยกไม่ได้บอก": [], "ชื่อสื่อข่าวในข้อความเดิม": "ไม่มี",
                                "ผู้พูดหรือผู้ออกข้อมูล": "Zernio" if a["ผู้ถูกเอ่ย"] == "เจ้าของข้อมูล" else "ไม่มี", "ข้อความใหม่": a["ข้อความใหม่"]})
                return out
            dd, b4, af, six, how = run5b(d, code, res, f"{k[:4]}_{j.name}", replies)
            lost = [c for c, f in good(b4).items() if c not in good(af) or good(af)[c]["ข้อความ"] != f["ข้อความ"]]
            n6 = {x["รหัส"] for x in six["ข้อเท็จจริงใหม่ที่ตรวจแล้ว"]}
            assert n6 == set(good(af)), (n6, set(good(af)))
            assert len(af["ข้อเท็จจริง"]) == len({f["รหัส"] for f in af["ข้อเท็จจริง"]}), "รหัสซ้ำ"
            tot = [tot[0] + len(good(b4)), tot[1] + len(good(af))]
            print(f"{j.name} · เหมือนแล็บ 3 {same} · ก่อน {len(good(b4))} หลัง {len(good(af))} · หาย {lost} · 5.6 ใหม่ {len(n6)} ช่องว่าง {len(six['ช่องว่างที่ห้ามเขียนเกิน'])}\n    " + how.replace("\n", "\n    "))
            for r in af["กิ่ง"]:
                print("      ", r["รหัส"], r["ผล"], r["สถานะหลักฐาน"], r["ข้อเท็จจริง"], "| ช่องว่าง:", r["ช่องว่าง"][-110:])
    print("รวม ก่อน", tot[0], "หลัง", tot[1])
