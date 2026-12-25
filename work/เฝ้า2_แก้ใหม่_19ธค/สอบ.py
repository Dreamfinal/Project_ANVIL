"""สอบ 40 ใบ + สอบซ้ำ 8 ใบ ด้วยฉบับที่แช่ไว้ → python สอบ.py <ฉบับ> [ตรวจ]"""
from กรรมการ import *; import time
ED = sys.argv[1]; CS = [c for _, c in EXAM]; REP = [c for i, c in enumerate(CS) if i % 5 == 2] if len(CS) == 40 else []
def produce():
    t = time.time()
    with ThreadPoolExecutor(20) as ex: A = [ex.submit(story, c, ED) for c in CS]; B = [ex.submit(story, c, ED, 1) for c in REP]; X, Y = [f.result() for f in A], [f.result() for f in B]
    good = lambda x: "b" in x and "พัง" not in x["b"]  # noqa: E731
    print("สำเร็จ", sum(map(good, X)), "/", len(X), "ซ้ำ", sum(map(good, Y)), "/", len(Y), "token", sum(x["token"] for x in X + Y), "เฉลี่ย", sum(x["token"] for x in X) // len(X), "ถามซ้ำ", sum(x["a"]["ครั้ง"] + x["b"]["ครั้ง"] - 2 for x in X + Y if good(x)), "วินาที", round(time.time() - t)); return X, Y
if __name__ == "__main__":
    K, _, _ = keys(); assert all(len(K[m]) == len(CS) for m in K), "เฉลยต้องครบก่อน"
    X, Y = produce(); [show(x) for x in X]; print("\n==== สอบซ้ำ"); D = {x["ข่าว"]: x for x in X}
    for y in Y:
        a, b = D[y["ข่าว"]], y; print(HEAD[y["ข่าว"]][:80], *[f"\n   {v['a']['record']['ระดับเงิน']} {v['a']['record']['ผู้อ่านหลัก']} | {v['b']['record']['คำถามหลัก'][:170]} | {v['b']['note'][:60]}" for v in (a, b)])
