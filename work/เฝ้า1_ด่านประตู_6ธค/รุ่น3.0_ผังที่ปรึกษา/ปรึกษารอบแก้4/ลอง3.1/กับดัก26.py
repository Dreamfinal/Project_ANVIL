from datetime import datetime
import ชุดถาม as Q


# ตัวเลือกเริ่มต้น
# สถานะ 1 / ทาง 1 / บทบาท 1 / ขอบเขต 2
# อะไรเปลี่ยน 1 / ไม่มีวัน / ไม่เสียหาย / ไม่มีจุดค้าง

CASES = [
    (
        "01 โรงงานในนิคม",
        "รัฐบาลมีมติปรับลดค่าไฟ 0.50 บาทต่อหน่วย "
        "เฉพาะโรงงานในนิคมแห่งเดียว",
        {},
        "ตก",
    ),
    (
        "02 โครงการบริษัทเดียว",
        "กระทรวงการคลังจะเสนอโครงการลงทุนของบริษัทเดียว "
        "ให้คณะรัฐมนตรีพิจารณาอนุมัติ ภายในเดือน ธ.ค.2570",
        dict(st=3, role=5, scope=4, ch=2, wait=2),
        "ตก",
    ),
    (
        "03 เฉพาะผู้ลงทะเบียน",
        "รัฐบาลมีมติปรับลดราคาขายปลีก 5 บาท "
        "เฉพาะผู้ลงทะเบียนเท่านั้น",
        {},
        "ตก",
    ),
    (
        "04 คนละเหตุการณ์",
        "รัฐบาลมีมติปรับลดราคาขายปลีกดีเซล 1 บาทต่อลิตร "
        "ขณะที่เบนซินคงเดิมตามมติอีกครั้ง",
        {},
        "สั้น",
    ),
    (
        "05 คนละเวลา",
        "รัฐบาลมีมติปรับลดราคาขายปลีกดีเซล 1 บาทต่อลิตร "
        "ขณะที่เดือนก่อนเบนซินคงเดิม",
        {},
        "สั้น",
    ),
    (
        "06 สินค้าเดียวคนละเวลา",
        "รัฐบาลมีมติปรับลดราคาขายปลีกดีเซล 1 บาทต่อลิตร "
        "ขณะที่ดีเซลเมื่อปีก่อนคงเดิม",
        dict(gap=2),
        "สั้น",
    ),
    (
        "07 มีเหตุผลอธิบายความต่าง",
        "รัฐบาลมีมติปรับลดราคาขายปลีกดีเซล 1 บาทต่อลิตร "
        "ขณะที่เบนซินคงเดิมเพราะต้นทุนยังสูง",
        dict(gap=2),
        "สั้น",
    ),
    (
        "08 ราคาสาธารณะจริง",
        "รัฐบาลมีมติปรับลดราคาขายปลีกดีเซล 1 บาทต่อลิตร "
        "ขณะที่เบนซินคงเดิม",
        {},
        "เจาะ",
    ),
    (
        "09 ไม่มีผู้ตัดสินใจแต่ Luna ยืนยันกว้าง",
        "ราคาขายปลีกดีเซลลดลง 1 บาทต่อลิตรทั่วประเทศ",
        dict(scope=1),
        "สั้น",
    ),
    (
        "10 ขาดทั้งผู้ตัดสินใจและขอบเขต",
        "ราคาขายปลีกดีเซลลดลง 1 บาทต่อลิตร",
        dict(scope=4),
        "ตก",
    ),
    (
        "11 รอมาตรการภาษี",
        "กระทรวงการคลังจะเสนอเรื่องนี้ภายในเดือน ธ.ค.2570 "
        "เป็นมาตรการหักลดหย่อนภาษีถาวร "
        "ให้คณะรัฐมนตรีพิจารณาอนุมัติ "
        "เพื่อให้มีผลตั้งแต่วันที่ 1 ม.ค.2570",
        dict(st=3, role=5, scope=4, ch=2, wait=2),
        "ก้ำกึ่ง",
    ),
    (
        "12 ต้องขออนุญาตก่อน",
        "ผู้ซื้อที่ดินต้องได้รับอนุมัติล่วงหน้า "
        "และต้องขออนุญาตก่อน",
        dict(way=2, ch=2, hurt=1),
        "ตก",
    ),
    (
        "13 English public fare",
        "The government approved a cut in public transport "
        "fares of 2 baht per trip.",
        {},
        "สั้น",
    ),
    (
        "14 English two products",
        "The government approved a cut in retail prices "
        "for diesel of 1 baht per litre, "
        "while gasoline remained unchanged.",
        {},
        "เจาะ",
    ),
    (
        "15 English separate decision",
        "The government approved a cut in retail prices "
        "for diesel of 1 baht per litre, while gasoline "
        "remained unchanged under a separate decision.",
        {},
        "สั้น",
    ),
    (
        "16 English restricted price",
        "The government approved a cut in electricity "
        "tariffs of 2 baht only for one factory.",
        {},
        "ตก",
    ),
    (
        "17 English actual data theft",
        "Passport data of 1.7 million passengers "
        "were stolen from the airport.",
        dict(way=2, role=2, ch=3, hurt=2),
        "สั้น",
    ),
    (
        "18 English no data stolen",
        "The company said there was no evidence "
        "that customer data were stolen.",
        dict(way=2, role=2, ch=3, hurt=2),
        "ตก",
    ),
    (
        "19 English investigation only",
        "The company is investigating whether "
        "customer records were stolen.",
        dict(way=2, role=2, ch=3, hurt=2),
        "ตก",
    ),
    (
        "20 English confirmed deadline",
        "Customers must apply by December 17, 2026.",
        dict(role=2, ch=2, day=1),
        "สั้น",
    ),
    (
        "21 English effective date",
        "Customers can apply starting on December 17, 2026.",
        dict(role=2, ch=2, day=1),
        "ตก",
    ),
    (
        "22 English consultation",
        "Customers may submit comments for the public "
        "consultation by December 17, 2026.",
        dict(role=2, ch=2, day=1),
        "ตก",
    ),
    (
        "23 English set is a verb",
        "Managers set 5 new targets and reported "
        "that revenue rose 10 percent.",
        dict(role=4, scope=1, ch=5),
        "ตก",
    ),
    (
        "24 English real stock index",
        "The SET index rose 1.2 percent to 1,350 points.",
        dict(role=4, scope=1, ch=5),
        "สั้น",
    ),
    (
        "25 English Thai orders suspended",
        "The supplier suspended chip orders for "
        "data centres in Thailand.",
        dict(role=6, ch=8, hurt=1),
        "สั้น",
    ),
    (
        "26 English pending investigation",
        "The exchange suspended trading. "
        "Investors can sell until 17 December 2026. "
        "The matter is under investigation.",
        dict(role=4, ch=2, hurt=1, day=1, gap=1),
        "เจาะ",
    ),
]


def answer(choice, section=1):
    return {"เลือก": choice, "ท่อน": section}


def run_case(text, opt):
    n = {
        "หัว": "ข่าวทดสอบ",
        "ย่อหน้า": [text],
        "เวลา": datetime(2026, 12, 12, 10, 0),
    }

    pcs = [
        {"n": 1, "ย่อหน้า": 1, "ข้อความ": text},
    ]

    s = Q.Story(n, pcs)

    st = opt.get("st", 1)
    way = opt.get("way", 1)
    role = opt.get("role", 1)
    scope = opt.get("scope", 2)
    ch = opt.get("ch", 1)
    day = opt.get("day", 4)
    hurt = opt.get("hurt", 4)
    gap = opt.get("gap", 3)
    wait = opt.get("wait", 4)

    a = {
        "ประโยคหลัก": 1,
        "สถานะ": answer(st),
        "ทางถึงผู้อ่าน": answer(way),
        "บทบาท": answer(role),
        "ขอบเขต": answer(scope, 0 if scope == 4 else 1),
        "อะไรเปลี่ยน": answer(ch, 0 if ch == 9 else 1),
    }

    b = {
        "วันที่": answer(day, 0 if day == 4 else 1),
        "ความเสียหาย": answer(hurt, 0 if hurt == 4 else 1),
        "จุดค้าง": answer(gap, 0 if gap == 3 else 1),
        "จุดค้าง_ท่อนที่สอง": 1 if gap == 2 else 0,
        "ต้นทาง": 1,
    }

    if st == 3:
        b["รอ"] = answer(wait, 0 if wait == 4 else 1)

    j = Q.judge1(s, a)

    if j["ผล"] == "ตก":
        return j

    return Q.judge2(s, j, b)


def test_all():
    failed = []

    for name, text, opt, expected in CASES:
        result = run_case(text, opt)
        actual = result["ผล"]

        print(
            "ผ่าน" if actual == expected else "ผิด",
            name,
            "คาด", expected,
            "ได้", actual,
            result["เหตุ"],
        )

        if actual != expected:
            failed.append((name, expected, actual))

    print("ผ่าน", len(CASES) - len(failed), "/", len(CASES))

    assert not failed, failed


if __name__ == "__main__":
    test_all()
