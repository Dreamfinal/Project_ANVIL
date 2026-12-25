
# ==== กล่อง 4.9 "ปิดต้นไม้" (ไม่เรียก AI): งานในวงล้ม → เสียเฉพาะคำถามของรอบที่ล้ม ต้นไม้โตต่อ · ล้มติดกันเกินสองครั้ง = เก็บของที่มีไปเขียน ไม่ทิ้งทั้งข่าว
FALLS = 2  # ครั้งที่ล้มติดกัน · กล่อง 4.6 ล้างเมื่อเดินได้
if stage != "before":
    stop("กล่องนี้ไม่ควรถูกถาม AI")
if find(BOOK_F):
    book = load_book()
    for b in book["กำลังเจาะ"]:
        log(f"งานล้ม เสียคำถาม {b['รหัส']}: {b['คำถาม']}")
        close_slot(b, "ค้นไม่สำเร็จ")
        book["ตัดแล้ว"].append({"กิ่ง": b["รหัส"], "แม่": b.get("แม่") or "", "คำถาม": b["คำถาม"], "ชนิด": "ล้ม", "เหตุ": "งานล้ม", "ข้อเท็จจริง": []})
        book["เลขสูงสุด"] = max(book.get("เลขสูงสุด", 0), num(b["รหัส"]))
    book["กำลังเจาะ"] = []
    book["ล้มติดกัน"] = book.get("ล้มติดกัน", 0) + 1
    if book["ล้มติดกัน"] <= FALLS:
        print(f"ข่าว {code}: งานในวงล้มครั้งที่ {book['ล้มติดกัน']} ติดกัน โตต่อโดยไม่มีคำถามของรอบนี้")
        answer({"result": {"port": "โตต่อ", "files": rest() + final_files() + [book_file()], "note": "งานในวงล้ม เสียเฉพาะคำถามของรอบนี้ ต้นไม้โตต่อ"}})
        sys.exit(0)
    left, book["คิว"] = book["คิว"], []
    for b in left:
        log(f"ไม่ได้เจาะ {b['รหัส']} เพราะวงล้ม: {b['คำถาม']}")
    fold_thin()
    files, new = rest() + final_files(), [k for k in unsent() if fine(k)]
    if new or not book.get("ชุด"):
        book["ส่งแล้ว"], book["ชุด"] = [*(book.get("ส่งแล้ว") or []), *unsent()], (book.get("ชุด") or 0) + 1
        answer({"result": {"port": "ไปต่อ", "files": files + [book_file()], "note": f"วงล้มติดกัน {book['ล้มติดกัน']} ครั้ง ใช้ของที่เก็บไว้ · คำถามที่ไม่ได้เจาะ {len(left)}"}})
    else:
        answer({"result": {"port": "พักงาน", "files": files + [book_file()], "note": f"วงล้มติดกัน {book['ล้มติดกัน']} ครั้ง กิ่งที่ได้ส่งไปเขียนหมดแล้ว · คำถามที่ไม่ได้เจาะ {len(left)}"}})
elif find(FACT_F):
    print(f"ข่าว {code}: ใช้ผลเจาะรอบแรกไปต่อ")
    answer({"result": {"port": "ไปต่อ", "files": keep_all([]), "note": "ใช้ผลเจาะรอบแรก"}})
else:
    answer({"result": {"port": "พักงาน", "files": keep_all([]), "note": "เจาะรอบแรกไม่สำเร็จ ยังไม่มีผลกิ่ง"}})
