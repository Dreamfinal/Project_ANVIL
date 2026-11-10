# ANVIL: install a team member's machine (phase 7 item 4). Made by the owner's Server for one member
# (anvil/installer.py fills in the values below). Windows PowerShell 5.1.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}
try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12 } catch {}

$Server   = '__SERVER__'
$ServerId = '__SERVER_ID__'
$Ticket   = '__TICKET__'
$Member   = '__MEMBER__'
$Code     = '__CODE__'
$UseSheet = __SHEET__
$Spec     = if ($UseSheet) { 'sheet' } else { $Server }
$Dir      = if ($env:ANVIL_WORKER_HOME) { $env:ANVIL_WORKER_HOME } else { Join-Path $env:LOCALAPPDATA 'ANVIL-Worker' }
$App      = Join-Path $Dir 'app'
$KeyFile  = Join-Path $Dir 'worker-key.json'
$Start    = Join-Path $Dir 'start-worker.ps1'
$Auto     = [bool]$env:ANVIL_INSTALL_YES   # tests: answer yes, no windows

Add-Type -AssemblyName System.Windows.Forms
function Ask([string]$text) {
  if ($Auto) { return $true }
  return [System.Windows.Forms.MessageBox]::Show($text, 'ANVIL', 'YesNo', 'Question') -eq 'Yes'
}
function Say([string]$text) { Write-Host $text }
function Step([string]$text) { Write-Host ''; Write-Host "== $text" -ForegroundColor Cyan }
function Fail([string]$text) {
  Write-Host ''
  Write-Host "X $text" -ForegroundColor Red
  if (-not $Auto) { [System.Windows.Forms.MessageBox]::Show($text, 'ANVIL', 'OK', 'Error') | Out-Null }
  exit 1
}
function Refresh-Path {
  $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
}
function Q([string]$s) { "'" + $s.Replace("'", "''") + "'" }

# ---------------------------------------------------------------- 0. what will happen
$intro = "ติดตั้งเครื่องรับงาน ANVIL ของ $Member`n`n" +
  "1. ลง Python ถ้าเครื่องนี้ยังไม่มี`n" +
  "2. ลงโปรแกรมเครื่องรับงานจากเครื่องหัวหน้า ไว้ที่ $Dir`n" +
  "3. ลง Codex ถ้ายังไม่มี (ถามก่อน) แล้วให้คุณล็อกอินเองในเบราว์เซอร์`n" +
  "4. ทำไอคอน `"เปิดเครื่องรับงาน ANVIL`" บนเดสก์ท็อป`n" +
  "5. เปิดเครื่องรับงาน รหัสจับคู่ $Code (ต้องตรงกับหน้าเว็บทีม)`n`n" +
  "เครื่องนี้จะรับเฉพาะงานที่คุณกดรันเอง ใช้โควตา Codex ของคุณ ผลเก็บที่เครื่องหัวหน้า`n" +
  "งานที่รันมาจากผังของหัวหน้า: สคริปต์ Python ในผังรันบนเครื่องนี้ได้ ใช้เฉพาะกับหัวหน้าที่ไว้ใจ`n`nเริ่มเลยไหม?"
if (-not (Ask $intro)) { Say 'ยกเลิกแล้ว ไม่ได้ลงอะไร'; exit 0 }

# ---------------------------------------------------------------- 1. the owner's machine, before the ticket goes there
Step 'ตรวจเครื่องหัวหน้า'
try { $h = Invoke-RestMethod -UseBasicParsing -Uri "$Server/api/health" -MaximumRedirection 0 -TimeoutSec 30 }
catch { Fail "ต่อเครื่องหัวหน้าไม่ได้ ($Server)`nเครื่องหัวหน้าปิดอยู่ หรือเปิดทางเข้าใหม่จนที่อยู่เปลี่ยน`nให้โหลดตัวติดตั้งใหม่จากเว็บทีม แล้วเปิดอีกครั้ง" }
if ($h.service -ne 'anvil' -or $h.server_id -ne $ServerId) { Fail "ที่อยู่ $Server ไม่ใช่เครื่อง ANVIL ของหัวหน้าคนนี้ ไม่ทำต่อ" }
Say "เครื่องหัวหน้า: $Server"

# ---------------------------------------------------------------- 2. Python
Step 'Python'
function Test-Python([string]$exe, [string[]]$pre) {
  try {
    $out = @(& $exe @pre -c "import sys; print(sys.executable); print(sys.version_info >= (3, 10))" 2>$null)
    if ($LASTEXITCODE -eq 0 -and $out.Count -ge 2 -and $out[1].Trim() -eq 'True') { return $out[0].Trim() }
  } catch {}
  return $null
}
function Find-Python {
  if ($env:ANVIL_PYTHON) { $p = Test-Python $env:ANVIL_PYTHON @(); if ($p) { return $p } }
  if (Get-Command py -ErrorAction SilentlyContinue) { $p = Test-Python 'py' @('-3'); if ($p) { return $p } }
  if (Get-Command python -ErrorAction SilentlyContinue) { $p = Test-Python 'python' @(); if ($p) { return $p } }
  $found = @(Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe" -ErrorAction SilentlyContinue | Sort-Object FullName -Descending)
  foreach ($f in $found) { $p = Test-Python $f.FullName @(); if ($p) { return $p } }
  return $null
}
$Py = Find-Python
if (-not $Py) {
  if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
    Start-Process 'https://www.python.org/downloads/windows/'
    Fail "เครื่องนี้ยังไม่มี Python และลงให้เองไม่ได้ (ไม่มี winget)`nลง Python 3.13 จากหน้าเว็บ python.org ที่เปิดให้ (ติ๊ก `"Add python.exe to PATH`") แล้วเปิดตัวติดตั้งนี้อีกครั้ง"
  }
  if (-not (Ask "เครื่องนี้ยังไม่มี Python`nลง Python 3.13 (จาก python.org ผ่าน winget ของ Windows) เลยไหม?")) { Fail 'ต้องมี Python ก่อน เครื่องรับงานจึงทำงานได้' }
  Say 'กำลังลง Python 3.13 …'
  & winget install -e --id Python.Python.3.13 --scope user --silent --accept-package-agreements --accept-source-agreements
  Refresh-Path
  $Py = Find-Python
  if (-not $Py) { Fail 'ลง Python แล้วแต่ยังหาไม่เจอ ปิดหน้าต่างนี้แล้วเปิดตัวติดตั้งอีกครั้ง' }
}
Say "ใช้ $Py"

# ---------------------------------------------------------------- 3. the Worker's files, from the owner's machine
Step 'โปรแกรมเครื่องรับงาน'
New-Item -ItemType Directory -Force -Path $Dir | Out-Null
$zip = Join-Path $env:TEMP ("anvil-worker-kit-" + [guid]::NewGuid().ToString('N') + '.zip')
try {
  Invoke-WebRequest -UseBasicParsing -Uri "$Server/api/members/worker-kit" -Headers @{ 'X-Member-Ticket' = $Ticket } `
    -OutFile $zip -MaximumRedirection 0 -TimeoutSec 120
} catch {
  $why = "$($_.Exception.Message)"
  if ($why -match '403') { Fail "ตั๋วในตัวติดตั้งนี้ใช้ไม่ได้แล้ว (ใช้ไปแล้ว หมดอายุ หรือถูกระงับ)`nโหลดตัวติดตั้งใหม่จากเว็บทีม" }
  Fail "โหลดโปรแกรมเครื่องรับงานจากเครื่องหัวหน้าไม่ได้: $why"
}
if (Test-Path $App) { Remove-Item $App -Recurse -Force }
Expand-Archive -Path $zip -DestinationPath $App -Force
Remove-Item $zip -Force
if (-not (Test-Path (Join-Path $App 'run_worker.py'))) { Fail 'ไฟล์โปรแกรมเครื่องรับงานไม่ครบ' }
Say "ลงไว้ที่ $App"

# ---------------------------------------------------------------- 4. Codex
function Find-Codex {
  foreach ($n in 'codex.cmd', 'codex.exe', 'codex') { $c = Get-Command $n -ErrorAction SilentlyContinue; if ($c) { return $c.Source } }
  # the copy the Codex desktop app installs (the Worker finds it there too: worker.find_cli)
  $app = Get-ChildItem (Join-Path $env:LOCALAPPDATA 'OpenAI\Codex\bin') -Recurse -Filter 'codex.exe' -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
  if ($app) { return $app.FullName }
  return $null
}
function Codex-LoggedIn([string]$exe) {
  try { & $exe login status *> $null; return $LASTEXITCODE -eq 0 } catch { return $false }
}
if (-not $env:ANVIL_INSTALL_NO_CODEX) {
  Step 'Codex'
  $Codex = Find-Codex
  if (-not $Codex) {
    if (Ask "เครื่องนี้ยังไม่มี Codex`nลง Codex เลยไหม? (ลง Node.js ด้วยถ้ายังไม่มี ใช้เวลาไม่กี่นาที)`n`nถ้าไม่ลง เครื่องนี้รับได้เฉพาะงานที่ไม่ใช้ AI") {
      if (-not (Get-Command npm.cmd -ErrorAction SilentlyContinue)) {
        if (-not (Get-Command winget -ErrorAction SilentlyContinue)) { Fail 'ลง Node.js ให้เองไม่ได้ (ไม่มี winget) ลง Node.js LTS จาก nodejs.org แล้วเปิดตัวติดตั้งนี้อีกครั้ง' }
        Say 'กำลังลง Node.js …'
        & winget install -e --id OpenJS.NodeJS.LTS --silent --accept-package-agreements --accept-source-agreements
        Refresh-Path
      }
      $npm = Get-Command npm.cmd -ErrorAction SilentlyContinue
      if (-not $npm) { Fail 'ลง Node.js แล้วแต่ยังหา npm ไม่เจอ ปิดหน้าต่างนี้แล้วเปิดตัวติดตั้งอีกครั้ง' }
      Say 'กำลังลง Codex …'
      & $npm.Source install -g '@openai/codex'
      Refresh-Path
      $Codex = Find-Codex
      if (-not $Codex) { Say 'ลง Codex แล้วแต่ยังหาไม่เจอ เปิดเครื่องรับงานใหม่อีกครั้งภายหลังได้' }
    } else { Say 'ไม่ลง Codex: รับเฉพาะงานที่ไม่ใช้ AI' }
  }
  if ($Codex) {
    if (Codex-LoggedIn $Codex) { Say 'Codex ล็อกอินอยู่แล้ว' }
    else {
      Say 'ล็อกอิน Codex ด้วยบัญชีของคุณเอง: เบราว์เซอร์จะเปิดขึ้นมา ล็อกอินให้เสร็จแล้วกลับมาที่หน้าต่างนี้'
      & $Codex login
      if (-not (Codex-LoggedIn $Codex)) { Say 'ยังไม่ได้ล็อกอิน Codex: ล็อกอินทีหลังได้ด้วยคำสั่ง codex login แล้วเปิดเครื่องรับงานใหม่' }
    }
  }
}

# ---------------------------------------------------------------- 5. how to open it next time
Step 'ไอคอนเปิดเครื่องรับงาน'
$pc = if ($env:COMPUTERNAME) { $env:COMPUTERNAME } else { 'PC' }
$run = "& $(Q $Py) $(Q (Join-Path $App 'run_worker.py')) --server $(Q $Spec) --name $(Q $pc) --slots 1 --key-file $(Q $KeyFile)"
$startText = @(
  "`$Host.UI.RawUI.WindowTitle = 'ANVIL เครื่องรับงาน'",
  "try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}",
  "`$env:PYTHONIOENCODING = 'utf-8'",
  "Write-Host 'เครื่องรับงาน ANVIL ของ $($Member.Replace("'", "''")) · ปิดหน้าต่างนี้ = หยุดรับงาน'",
  $run,
  "Read-Host 'เครื่องรับงานหยุดแล้ว กด Enter เพื่อปิด'"
) -join "`r`n"
[IO.File]::WriteAllText($Start, $startText, (New-Object Text.UTF8Encoding $true))
function Make-Shortcut([string]$path, [int]$style) {
  $ws = New-Object -ComObject WScript.Shell
  $l = $ws.CreateShortcut($path)
  $l.TargetPath = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
  $l.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$Start`""
  $l.WorkingDirectory = $Dir
  $l.WindowStyle = $style
  $l.Description = 'ANVIL เครื่องรับงาน'
  $l.Save()
}
if (-not $env:ANVIL_INSTALL_NO_SHORTCUTS) {
  Make-Shortcut (Join-Path ([Environment]::GetFolderPath('Desktop')) 'เปิดเครื่องรับงาน ANVIL.lnk') 1
  Say 'ทำไอคอน "เปิดเครื่องรับงาน ANVIL" บนเดสก์ท็อปแล้ว'
  if (Ask "ให้เครื่องรับงานเปิดเองทุกครั้งที่เปิดเครื่อง (ล็อกอิน Windows) ไหม?`n`nเปิดเองแล้วรับเฉพาะงานที่คุณสั่ง ปิดได้ทุกเมื่อด้วยการลบไอคอนในโฟลเดอร์ Startup") {
    Make-Shortcut (Join-Path ([Environment]::GetFolderPath('Startup')) 'เปิดเครื่องรับงาน ANVIL.lnk') 7
    Say 'ตั้งให้เปิดเองตอนเปิดเครื่องแล้ว'
  }
}

# ---------------------------------------------------------------- 6. join with the ticket and start
Step 'เปิดเครื่องรับงาน'
if (Test-Path $KeyFile) { Remove-Item $KeyFile -Force }   # this installer's ticket decides which machine is the member's
Say "รหัสจับคู่ของคุณ: $Code (ต้องตรงกับหน้าเว็บทีม) · หัวหน้าอนุมัติแล้วเครื่องเริ่มรับงานเอง"
Say 'ปิดหน้าต่างนี้ = หยุดรับงาน · ครั้งต่อไปเปิดจากไอคอน "เปิดเครื่องรับงาน ANVIL" บนเดสก์ท็อป'
$env:PYTHONIOENCODING = 'utf-8'
$wargs = @((Join-Path $App 'run_worker.py'), '--server', $Spec, '--ticket', $Ticket, '--name', $pc, '--slots', '1', '--key-file', $KeyFile)
if ($env:ANVIL_INSTALL_IDLE_EXIT) { $wargs += @('--idle-exit', $env:ANVIL_INSTALL_IDLE_EXIT) }
& $Py @wargs
exit $LASTEXITCODE
