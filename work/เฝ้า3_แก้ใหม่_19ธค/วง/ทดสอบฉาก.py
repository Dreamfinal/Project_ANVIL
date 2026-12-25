"""ฉากสอบเปิดได้ทุกกล่องไหม (ขั้น before เท่านั้น 0 token) และไม่มีข้อของกิ่งที่ถูกถามหลุดเข้าไปในใบ"""
import sys; from สอบ import *
if __name__ == "__main__":
    pool = sorted(k for k, d in DUG.items() if d["fine"] and f"{k[0]}/ท้าย" in USE and facts_of(*k)); random.Random(3).shuffle(pool); n = 0
    for c, b in pool[:int(sys.argv[1])]:
        need = mother(c, b) or DUG[c, b]["kind"] == "สำรอง"; leak = [one(f["ข้อความ"]) for f in facts_of(c, b)]
        if need:
            x = job("4.8", c, scene(c, [b]), "before", notes={N: "# x\n"})[0]; assert "prompt" in x, (c, b, str(x)[:300]); assert not any(l in x["prompt"] for l in leak), ("รั่ว", c, b); p8 = x["prompt"]
        t = ticket_of(c, b); x = job("4.6", c, scene(c, [b], [t] if need else []), "before")[0]; assert "prompt" in x, (c, b, str(x)[:300]); assert all(l in x["prompt"].split("# กิ่งที่เพิ่งเจาะได้")[1] for l in leak) and not any(l in x["prompt"].split("# กิ่งที่เพิ่งเจาะได้")[0] for l in leak), ("รั่ว46", c, b); n += 1
    print("ผ่าน", n); print(p8[-2500:]); print("=====\n", x["prompt"][-2200:])
