"""Server console only: the OpenAI key and the monthly budget of the 🔌 ส่ง API boxes (chatbox.py), and a way to let
a job ask again after the AI company declined it. Each box is allowed one by one on the owner's screen (💰 อนุญาต).

    server/.venv/Scripts/python.exe server/chat_api_admin.py status
    server/.venv/Scripts/python.exe server/chat_api_admin.py budget 200
    server/.venv/Scripts/python.exe server/chat_api_admin.py key
    server/.venv/Scripts/python.exe server/chat_api_admin.py retry-rejected <job_id>

Run it with the Windows account and ANVIL_DATA_DIR of the Server. The key is kept with Windows DPAPI.
"""
import argparse
import json
import os
import re
from pathlib import Path

from anvil.chatbox import KEY_FILE, ledger
from anvil.secretbox import store_put


def enter_key(directory):
    if os.name != "nt":
        raise SystemExit("ต้องใช้ Windows DPAPI สำหรับเก็บคีย์")
    from tkinter import Button, Entry, Label, StringVar, TclError, Tk
    root = Tk()
    root.title("ANVIL · เก็บคีย์ OpenAI บน Server")
    root.attributes("-topmost", True)
    info = StringVar(value="บันทึกคีย์เข้ารหัสบน Server ใช้กับกล่อง 🔌 ส่ง API ทุกกล่อง")
    Label(root, textvariable=info).pack(padx=20, pady=12)
    field = Entry(root, show="*", width=48)
    field.pack()

    def save(value):
        value = value.strip()
        if not re.fullmatch(r"sk-[A-Za-z0-9_-]+", value):
            info.set("รูปแบบคีย์ไม่ถูกต้อง กรุณาลองอีกครั้ง")
            return
        store_put(directory / KEY_FILE, "writer", value)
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
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("key", "status"):
        sub.add_parser(name)
    sub.add_parser("budget").add_argument("usd", type=int)
    sub.add_parser("retry-rejected").add_argument("job_id")
    args = parser.parse_args()
    directory = Path(os.environ.get("ANVIL_DATA_DIR", Path(__file__).resolve().parents[1] / "data"))
    directory.mkdir(parents=True, exist_ok=True)
    if args.action == "key":
        enter_key(directory)
        return
    with ledger(directory) as db, db:
        if args.action == "budget":
            if not 0 <= args.usd <= 1_000_000:
                parser.error("วงเงินต้องอยู่ระหว่าง 0 ถึง 1,000,000 ดอลลาร์")
            db.execute("UPDATE policy SET usd=?", (args.usd,))
        elif args.action == "retry-rejected":
            changed = db.execute("UPDATE calls SET state='archived_rejection',digest=digest||':'||started "
                                 "WHERE job=? AND state='rejected' AND amount=0", (args.job_id,)).rowcount
            if not changed:
                parser.error("ไม่มีคำขอของงานนี้ที่ถูกปฏิเสธก่อนเริ่มเขียน")
        print(json.dumps({"budget_usd": db.execute("SELECT usd FROM policy").fetchone()[0],
                          "key_file_present": (directory / KEY_FILE).is_file()}))


if __name__ == "__main__":
    main()
