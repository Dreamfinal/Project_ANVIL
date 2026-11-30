"""Server console only. Configure the paid writer, or inspect its billing receipts."""
import argparse
import json
import os
import re
from pathlib import Path

from anvil import paid_writer as writer
from anvil.secretbox import store_put


def enter_key(directory):
    if os.name != "nt":
        raise SystemExit("ต้องใช้ Windows DPAPI สำหรับเก็บคีย์")
    from tkinter import Button, Entry, Label, StringVar, TclError, Tk
    root = Tk()
    root.title("ANVIL · เก็บคีย์นักเขียนบน Server")
    root.attributes("-topmost", True)
    info = StringVar(value="บันทึกคีย์เข้ารหัสบน Server การเปิดใช้งานตั้งค่าแยกจากช่องนี้")
    Label(root, textvariable=info).pack(padx=20, pady=12)
    field = Entry(root, show="*", width=48)
    field.pack()

    def save(value):
        value = value.strip()
        if not re.fullmatch(r"sk-[A-Za-z0-9_-]+", value):
            info.set("รูปแบบคีย์ไม่ถูกต้อง กรุณาลองอีกครั้ง")
            return
        store_put(directory / writer.KEY_FILE, "writer", value)
        root.destroy()

    def paste():
        try:
            value = root.clipboard_get()
        except TclError:
            info.set("อ่านคลิปบอร์ดไม่ได้")
            return
        save(value)

    Button(root, text="บันทึกคีย์จากช่องกรอก", command=lambda: save(field.get())).pack(pady=5)
    Button(root, text="วางคีย์แล้วบันทึก", command=paste).pack(pady=5)
    root.mainloop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("key", "disable", "status", "usage"):
        sub.add_parser(name)
    sub.add_parser("budget").add_argument("usd", type=int)
    enable = sub.add_parser("enable")
    enable.add_argument("published_version")
    enable.add_argument("--project", required=True, help="รหัสโปรเจกต์ OpenAI ที่ตั้งวงเงินของ ANVIL")
    sub.add_parser("retry-rejected").add_argument("job_id")
    args = parser.parse_args()
    directory = Path(os.environ.get("ANVIL_DATA_DIR", Path(__file__).resolve().parents[1] / "data"))
    directory.mkdir(parents=True, exist_ok=True)
    if args.action == "key":
        enter_key(directory)
        return
    if args.action == "usage":
        print(json.dumps(writer.usage_report(directory), indent=2, ensure_ascii=False))
        return
    with writer.ledger(directory) as db, db:
        if args.action == "budget":
            if not 0 <= args.usd <= 1_000_000:
                parser.error("วงเงินต้องอยู่ระหว่าง 0 ถึง 1,000,000 ดอลลาร์")
            db.execute("UPDATE policy SET usd=?", (args.usd,))
        elif args.action == "disable":
            db.execute("UPDATE policy SET version=''")
        elif args.action == "enable":
            from anvil import queue
            from anvil.db import get_db
            version = args.published_version
            factory = queue.on_version(get_db(), version)
            record = factory.flow_versions.find_one({"_id": version})
            if not record or factory.flow != writer.FLOW or writer.BOX not in record["compiled"]["boxes"]:
                parser.error("ต้องระบุเวอร์ชันที่เผยแพร่ของผังนักข่าว Sol API ที่มีกล่อง 6.2")
            if not (directory / writer.KEY_FILE).is_file() or not db.execute("SELECT usd FROM policy").fetchone()[0]:
                parser.error("ต้องตั้งคีย์และวงเงินก่อนเปิดใช้")
            if not re.fullmatch(r"proj_[A-Za-z0-9_-]{1,160}", args.project):
                parser.error("รหัสโปรเจกต์ OpenAI ต้องขึ้นต้นด้วย proj_")
            db.execute("UPDATE policy SET version=?,project=?", (version, args.project))
        elif args.action == "retry-rejected":
            changed = db.execute("UPDATE calls SET state='archived_rejection',digest=digest||':'||started "
                                 "WHERE job=? AND state='rejected' AND amount=0", (args.job_id,)).rowcount
            if not changed:
                parser.error("ไม่มีคำขอของงานนี้ที่ถูกปฏิเสธก่อนเริ่มเขียน")
        policy = dict(db.execute("SELECT usd,version FROM policy").fetchone())
        policy["key_file_present"] = (directory / writer.KEY_FILE).is_file()
        print(json.dumps(policy))


if __name__ == "__main__":
    main()
