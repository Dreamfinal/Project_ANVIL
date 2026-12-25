"""ส่งโจทย์รอบ N ให้ astra ผ่านแอป Codex (อ่านอย่างเดียว) · python ส่ง.py <N> [รหัสคุยต่อ]"""
import subprocess,sys,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent; n=sys.argv[1]; S=Path("C:/Users/win11/AppData/Local/Temp/claude/s/673676184554/scratchpad")
loc=subprocess.run(["powershell","-NoProfile","-Command","(Get-AppxPackage OpenAI.Codex).InstallLocation"],capture_output=True,text=True).stdout.strip()
exe=loc+"\\app\\resources\\codex.exe"; work=tempfile.mkdtemp(prefix="astra-")
base=[exe,"exec"]+(["resume",sys.argv[2]] if len(sys.argv)>2 else [])
opt=["-m","gpt-6.3-astra","-c",'model_reasoning_effort="high"',"--skip-git-repo-check","-o",str(H/f"คำตอบ_รอบ{n}.md")]+([] if len(sys.argv)>2 else ["-s","read-only","-C",work])
with open(S/f"astra_f2_{n}.log","w",encoding="utf8") as log:
    r=subprocess.run(base+opt+["-"],input=(H/f"โจทย์_รอบ{n}.md").read_text(encoding="utf8"),encoding="utf8",errors="replace",stdout=log,stderr=subprocess.STDOUT,timeout=1500,cwd=work)
print("จบ",r.returncode); t=(S/f"astra_f2_{n}.log").read_text(encoding="utf8"); print([l for l in t.splitlines() if "session id" in l][:1], t.strip().splitlines()[-2:] if r.returncode else "", [t.splitlines()[i+1] for i,l in enumerate(t.splitlines()) if l.strip()=="tokens used"])
