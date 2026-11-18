"""Copied into each upgraded index_desk.py by prepare-disclosure-desks.py."""

import os
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def cache(action, body):
    url = os.environ.get("ANVIL_DISCLOSURE_URL")
    token = os.environ.get("ANVIL_DISCLOSURE_TOKEN")
    if not url or not token:
        raise RuntimeError("เครื่องรับงานยังไม่ได้เปิดสิทธิ์ใช้ดัชนีประกาศร่วม")
    request = Request(url + "/" + action, data=encode(body).encode("utf-8"), method="POST",
                      headers={"Content-Type": "application/json", "X-Anvil-Job-Token": token})
    try:
        with build_opener(NoRedirect).open(request, timeout=60) as response:
            return json.load(response)
    except HTTPError as exc:
        raise RuntimeError(f"ดัชนีประกาศร่วมตอบกลับ {exc.code}: {exc.read(2048).decode('utf-8', 'replace')}") from None


def cache_window(spec, *, search=False):
    return dict(key=spec["key"], start=spec["start"], after=spec["need_from"],
                through=spec["through"] if search else spec.get("need", spec["through"]))


def cached_entries(request, ready, busy=None):
    for spec in request["needs"]:
        key = spec["key"]
        if key not in ready:
            result = cache("lookup", cache_window(spec))
            if result["entry"] is not None:
                ready[key] = result["entry"]
            elif busy is not None and result["busy"]:
                busy.add(key)
    return [spec for spec in request["needs"] if spec["key"] not in ready]


def send_index(ports, request, ready):
    emit(ports, "ส่งดัชนี", "indexed.json",
         bundle(request["packet"], [ready[spec["key"]] for spec in request["needs"]]))


def wait(ports, request):
    emit(ports, "รอดัชนี", "waiting.json", dict(packet=request["packet"], wait=request["wait"] + 1))


def route(ports, now):
    try:
        inp = input_object(ports)
        packet = inp.get("packet", inp)
        request = dict(packet=packet, needs=specs(packet, now), wait=inp.get("wait", 0))
    except (ValueError, KeyError, StopIteration, TypeError) as exc:
        emit(ports, "พักพร้อมเหตุผล", "hold.json", dict(status="HOLD", next="1.4",
             reason=str(exc) or "แฟ้มขาดช่วงเวลาจาก 1.1", input=locals().get("inp")))
        return
    ready = {}
    busy = set()
    missing = cached_entries(request, ready, busy)
    if not missing:
        send_index(ports, request, ready)
    elif request["wait"] >= WAIT_CHECKS:
        emit(ports, "พักพร้อมเหตุผล", "hold.json", dict(status="HOLD", next="1.4", packet=packet,
             reason="ยังรอดัชนีประกาศหลังรอครบกำหนด", resume="นำแฟ้มกลับเข้า 1.2.1 หลังโต๊ะดัชนีบันทึกผล"))
    elif all(spec["key"] in busy for spec in missing):
        wait(ports, request)
    else:
        emit(ports, "กวาดช่วงใหม่", "request.json", request)


def request_work(ports, request, now):
    ready = {}
    missing = cached_entries(request, ready)
    scan = []
    for spec in missing:
        reserved = cache("reserve", dict(cache_window(spec, search=True), resume=True))
        if reserved["status"] == "ready":
            ready[spec["key"]] = reserved["entry"]
        elif reserved["status"] == "reserved":
            lower = instant(reserved["scan_from"]).isoformat()
            scan.append(dict(spec, scan_from=lower))
    if scan:
        write("scan-request.json", dict(request, scan=scan))
        print(encode(scan))
        return
    if len(ready) == len(request["needs"]):
        send_index(ports, request, ready)
        text = "\n".join(dict.fromkeys(ref for entry in ready.values() for ref in entry["source_notes"]))
    else:
        wait(ports, request)
        text = "รอดัชนีของช่วงที่โต๊ะอื่นกำลังกวาด"
    Path("_แหล่งที่มา.md").write_text(text, "utf-8")
    print("ส่งผลแล้ว จบงาน")


def save(ports, request, now):
    data = load("index.json")
    scans = {s.get("scan_id", s["day"]): s for s in request["scan"]}
    if set(data) != set(scans):
        raise ValueError("ส่งผลให้ครบทุกช่วงที่ขอ")
    prepared = {}
    for scan_id, spec in scans.items():
        entry = data[scan_id]
        if "source" in spec:
            validate_entry(entry, spec)
            source = SOURCES[spec["source"]]
            entry = dict(entry, coverage=[f"{source} · {line}" for line in entry["coverage"]],
                         gaps=[f"{source} · {line}" for line in entry["gaps"]])
        rows = [dict({k: r[k] for k in ("issuer", "title", "locator", "url")},
                     first=r["from"], last=r["to"]) for r in entry["rows"]]
        prepared[spec["key"]] = dict(window=cache_window(spec, search=True), rows=rows,
                                     **{k: entry[k] for k in ("coverage", "gaps", "source_notes")},
                                     complete=entry["complete"] if "source" in spec else not entry["gaps"])
    ready = {key: cache("save", body)["entry"] for key, body in prepared.items()}
    refs = [ref for entry in ready.values() for ref in entry["source_notes"]]
    Path("_แหล่งที่มา.md").write_text("\n".join(dict.fromkeys(refs)), "utf-8")
    if cached_entries(request, ready):
        wait(ports, request)
    else:
        send_index(ports, request, ready)
