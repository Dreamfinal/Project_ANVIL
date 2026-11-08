# Run the "AI ทดลอง" flow once with two short news items and a dedicated worker that keeps its work folders.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$env:PYTHONIOENCODING = "utf-8"
$py = "server\.venv\Scripts\python.exe"
# the join token is kept protected (phase 5 C8); this machine asks the Server for it
$tok = (Invoke-RestMethod "http://127.0.0.1:8790/api/join-token").join_token
$work = "data\ai-work"
New-Item -ItemType Directory -Force $work, "data\flows" | Out-Null
# the sample flow ships in examples\ (data\ is not in Git); copy it in on a fresh machine
if (-not (Test-Path "data\flows\AI ทดลอง.json")) { Copy-Item "examples\AI ทดลอง.json" "data\flows\AI ทดลอง.json" }

$worker = Start-Process -FilePath $py -PassThru -WindowStyle Hidden `
  -ArgumentList @("server\run_worker.py", "--name", "ai-test", "--join-token", $tok, "--slots", "2",
                  "--keep-work", "--workdir", $work, "--idle-exit", "45", "--key-file", "data\ai-test-worker.json") `
  -RedirectStandardOutput "data\ai-test-worker.log"

$news1 = "ธนาคารแห่งประเทศไทยคงอัตราดอกเบี้ยนโยบายไว้ที่ 2.00% ในการประชุมวันที่ 5 พฤศจิกายน 2569 โดยให้เหตุผลว่าเงินเฟ้อทั่วไปยังต่ำกว่ากรอบเป้าหมาย และเศรษฐกิจฟื้นตัวช้ากว่าคาด"
$news2 = "ราคาทองคำในตลาดโลกปรับขึ้น 1.5% แตะ 3,120 ดอลลาร์ต่อออนซ์ หลังข้อมูลการจ้างงานสหรัฐฯ ออกมาต่ำกว่าคาด ทำให้นักลงทุนคาดว่าเฟดจะลดดอกเบี้ยเร็วขึ้น"
$out = & $py server\anvil_cli.py run "AI ทดลอง" --input "สรุปข่าว:ข่าว=$news1" --input "สรุปข่าว:ข่าว=$news2"
$out
$run = [regex]::Match(($out -join " "), "run_[0-9a-f]+").Value
$t0 = Get-Date
do {
  Start-Sleep -Seconds 10
  $st = & $py server\anvil_cli.py status $run
  "{0,4}s  {1}" -f [int]((Get-Date) - $t0).TotalSeconds, $st
} while ($st -match "^running" -and ((Get-Date) - $t0).TotalSeconds -lt 900)
$worker.WaitForExit(60000) | Out-Null
"RUN=$run"
