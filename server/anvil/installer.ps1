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
$Finder   = '__FINDER__'   # finds the owner's new address (installer.finder), base64 of a zip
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

# ---------------------------------------------------------------- 1. Python (first: it also finds a new address)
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

# ---------------------------------------------------------------- 2. the owner's machine, before the ticket goes there
Step 'ตรวจเครื่องหัวหน้า'
function Health([string]$url) {
  # only an answer from ANVIL counts (a closed tunnel answers with an error page)
  try { $r = Invoke-RestMethod -UseBasicParsing -Uri "$url/api/health" -MaximumRedirection 0 -TimeoutSec 30 } catch { return $null }
  if ($r -and $r.service -eq 'anvil') { return $r }
  return $null
}
$h = Health $Server
if (-not $h -and $UseSheet) {
  # the address in this file no longer answers: the owner's machine was opened again and got a new one (phase 7
  # item 107). The new address the owner's machine signed into the Google Sheet, checked like a Worker checks it
  Say "ที่อยู่ในไฟล์ติดตั้ง ($Server) ต่อไม่ได้แล้ว · กำลังหาที่อยู่ใหม่ของเครื่องหัวหน้า …"
  $fz = Join-Path $env:TEMP ("anvil-find-" + [guid]::NewGuid().ToString('N') + '.zip')
  $new = $null
  try {
    [IO.File]::WriteAllBytes($fz, [Convert]::FromBase64String($Finder))
    $old = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    $out = @(& $Py $fz $ServerId)
    $ErrorActionPreference = $old
    if ($LASTEXITCODE -eq 0 -and $out.Count -ge 1) { $new = "$($out[-1])".Trim() }
  } catch {}
  Remove-Item $fz -Force -ErrorAction SilentlyContinue
  if ($new) { $h = Health $new; if ($h) { $Server = $new; Say "เจอที่อยู่ใหม่: $Server" } }
}
if (-not $h) { Fail "ต่อเครื่องหัวหน้าไม่ได้ ($Server)`nเครื่องหัวหน้าปิดอยู่ หรือยังไม่ได้เปิดทางเข้าจากบ้านอื่น`nให้หัวหน้าเปิดเครื่อง แล้วเปิดตัวติดตั้งนี้อีกครั้ง" }
if ($h.service -ne 'anvil' -or $h.server_id -ne $ServerId) { Fail "ที่อยู่ $Server ไม่ใช่เครื่อง ANVIL ของหัวหน้าคนนี้ ไม่ทำต่อ" }
Say "เครื่องหัวหน้า: $Server"

# ---------------------------------------------------------------- 3. the Worker's files, from the owner's machine
Step 'โปรแกรมเครื่องรับงาน'
New-Item -ItemType Directory -Force -Path $Dir | Out-Null
$zip = Join-Path $env:TEMP ("anvil-worker-kit-" + [guid]::NewGuid().ToString('N') + '.zip')
try {
  Invoke-WebRequest -UseBasicParsing -Uri "$Server/api/members/worker-kit" -Headers @{ 'X-Member-Ticket' = $Ticket } `
    -OutFile $zip -MaximumRedirection 0 -TimeoutSec 120
} catch {
  $why = "$($_.Exception.Message)"
  $detail = ''
  try { $detail = ($_.ErrorDetails.Message | ConvertFrom-Json).detail } catch {}
  # 503 = the files on the owner's machine are incomplete (installer.KitIncomplete): their own Thai reason
  if ($why -match '503' -and $detail) { Fail "เครื่องหัวหน้ายังส่งโปรแกรมเครื่องรับงานให้ไม่ได้: $detail" }
  if ($why -match '403') { Fail "ไฟล์ติดตั้งนี้ใช้ไม่ได้แล้ว (เป็นไฟล์เก่า ใช้ติดตั้งไปแล้ว หมดอายุ หรือถูกระงับ)`nถ้าเครื่องนี้ติดตั้งเสร็จแล้ว ไม่ต้องติดตั้งซ้ำ: เปิดจากไอคอน `"เปิดเครื่องรับงาน ANVIL`" บนเดสก์ท็อป`nถ้ายังไม่เคยติดตั้ง: ลบไฟล์ติดตั้งเก่าในโฟลเดอร์ Downloads แล้วกด `"⬇ ติดตั้ง`" ที่เว็บทีม 1 ครั้ง แล้วเปิดไฟล์ที่เพิ่งโหลดเลย" }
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
  # "codex login status" answers on stderr ("Logged in using ChatGPT"): with 'Stop' PowerShell 5.1 takes that line
  # for an error and throws, so the exit code alone decides here
  $old = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
  try { & $exe login status 2>&1 | Out-Null; return $LASTEXITCODE -eq 0 } catch { return $false }
  finally { $ErrorActionPreference = $old }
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
# start-worker.ps1: from the desktop icon a window (closing it stops the machine); with -Auto (the team web's
# "anvil-worker://" link, owner 10 Nov 2026: "แค่กดรันมันก็ควรจะเปิดให้โดยอัติโนมัติ พอเลิกรันก็ปิดไป") no window,
# and it closes itself after 10 minutes without work. Only one runs at a time (worker.pid). The machine ends with
# 75 after ⟳ อัพเดท (phase 7 item 130: it put the new files in place): opened again at once, on the new files.
# ($p.Handle is read first: without it PowerShell 5.1 may not know a started process's exit code)
$startText = @(
  "param([switch]`$Auto)",
  "`$Host.UI.RawUI.WindowTitle = 'ANVIL เครื่องรับงาน'",
  "try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}",
  "`$env:PYTHONIOENCODING = 'utf-8'",
  "`$pidFile = $(Q (Join-Path $Dir 'worker.pid'))",
  "if (Test-Path `$pidFile) {",
  "  `$old = `$null; try { `$old = Get-Process -Id ([int](Get-Content `$pidFile -Raw)) -ErrorAction Stop } catch {}",
  "  if (`$old -and `$old.ProcessName -like 'python*') { if (-not `$Auto) { Write-Host 'เครื่องรับงานเปิดอยู่แล้ว (ทำงานอยู่เบื้องหลัง)'; Start-Sleep -Seconds 4 }; exit 0 }",
  "}",
  "`$wargs = @($(Q (Join-Path $App 'run_worker.py')), '--server', $(Q $Spec), '--name', $(Q $pc), '--slots', '1', '--key-file', $(Q $KeyFile))",
  "if (`$Auto) { `$wargs += @('--idle-exit', `$(if (`$env:ANVIL_AUTO_IDLE) { `$env:ANVIL_AUTO_IDLE } else { '600' })) }",
  "`$line = (`$wargs | ForEach-Object { '`"' + `$_ + '`"' }) -join ' '",
  "if (-not `$Auto) { Write-Host 'เครื่องรับงาน ANVIL ของ $($Member.Replace("'", "''")) · ปิดหน้าต่างนี้ = หยุดรับงาน' }",
  "do {",
  "  if (`$Auto) {",
  "    `$p = Start-Process -FilePath $(Q $Py) -ArgumentList `$line -WindowStyle Hidden -PassThru -RedirectStandardOutput $(Q (Join-Path $Dir 'worker-log.txt')) -RedirectStandardError $(Q (Join-Path $Dir 'worker-error.txt'))",
  "  } else {",
  "    `$p = Start-Process -FilePath $(Q $Py) -ArgumentList `$line -NoNewWindow -PassThru",
  "  }",
  "  `$null = `$p.Handle",
  "  Set-Content -Path `$pidFile -Value `$p.Id",
  "  `$p.WaitForExit()",
  "  `$rc = `$p.ExitCode",
  "  if (`$rc -eq 75 -and -not `$Auto) { Write-Host 'อัพเดทเครื่องรับงานแล้ว · กำลังเปิดใหม่ …' }",
  "} while (`$rc -eq 75)",
  "Remove-Item `$pidFile -ErrorAction SilentlyContinue",
  "if (-not `$Auto) { Read-Host 'เครื่องรับงานหยุดแล้ว กด Enter เพื่อปิด' }"
) -join "`r`n"
[IO.File]::WriteAllText($Start, $startText, (New-Object Text.UTF8Encoding $true))
# The icon is written with the Unicode shell-link call: WScript.Shell turns a Thai name (or a Thai desktop folder,
# e.g. OneDrive\เดสก์ท็อป) into "????" on a Windows whose language for non-Unicode programs is not Thai, and fails.
$LinkCode = @'
using System; using System.Runtime.InteropServices; using System.Runtime.InteropServices.ComTypes;
public static class AnvilLink {
  [ComImport, Guid("00021401-0000-0000-C000-000000000046")] class CShellLink {}
  [ComImport, InterfaceType(ComInterfaceType.InterfaceIsIUnknown), Guid("000214F9-0000-0000-C000-000000000046")]
  interface IShellLinkW {
    void GetPath([Out, MarshalAs(UnmanagedType.LPWStr)] System.Text.StringBuilder f, int n, IntPtr fd, uint fl);
    void GetIDList(out IntPtr p); void SetIDList(IntPtr p);
    void GetDescription([Out, MarshalAs(UnmanagedType.LPWStr)] System.Text.StringBuilder s, int n);
    void SetDescription([MarshalAs(UnmanagedType.LPWStr)] string s);
    void GetWorkingDirectory([Out, MarshalAs(UnmanagedType.LPWStr)] System.Text.StringBuilder s, int n);
    void SetWorkingDirectory([MarshalAs(UnmanagedType.LPWStr)] string s);
    void GetArguments([Out, MarshalAs(UnmanagedType.LPWStr)] System.Text.StringBuilder s, int n);
    void SetArguments([MarshalAs(UnmanagedType.LPWStr)] string s);
    void GetHotkey(out short k); void SetHotkey(short k);
    void GetShowCmd(out int c); void SetShowCmd(int c);
    void GetIconLocation([Out, MarshalAs(UnmanagedType.LPWStr)] System.Text.StringBuilder s, int n, out int i);
    void SetIconLocation([MarshalAs(UnmanagedType.LPWStr)] string s, int i);
    void SetRelativePath([MarshalAs(UnmanagedType.LPWStr)] string s, uint r);
    void Resolve(IntPtr h, uint f);
    void SetPath([MarshalAs(UnmanagedType.LPWStr)] string s);
  }
  public static void Save(string lnk, string target, string args, string dir, string desc, int show) {
    IShellLinkW l = (IShellLinkW)new CShellLink();
    l.SetPath(target); l.SetArguments(args); l.SetWorkingDirectory(dir); l.SetDescription(desc); l.SetShowCmd(show);
    ((IPersistFile)l).Save(lnk, true);
  }
}
'@
function Make-Shortcut([string]$path, [int]$style) {
  if (-not ('AnvilLink' -as [type])) { Add-Type -TypeDefinition $LinkCode -Language CSharp }
  # the same numbers as WScript.Shell's WindowStyle: 1 = a normal window, 7 = minimised (starting with Windows)
  [AnvilLink]::Save($path, "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe",
    "-NoProfile -ExecutionPolicy Bypass -File `"$Start`"", $Dir, 'ANVIL เครื่องรับงาน', $style)
  if (-not (Test-Path -LiteralPath $path)) { throw "ไม่มีไฟล์ $path" }
}
# an icon that cannot be made is not a reason to stop: the machine still joins and starts below
function Try-Shortcut([string]$folder, [int]$style) {
  try {
    $where = if ($env:ANVIL_INSTALL_LINK_DIR) { $env:ANVIL_INSTALL_LINK_DIR } else { [Environment]::GetFolderPath($folder) }  # tests
    if (-not $where) { throw "ไม่พบโฟลเดอร์ $folder" }
    Make-Shortcut (Join-Path $where 'เปิดเครื่องรับงาน ANVIL.lnk') $style
    return $true
  } catch {
    Write-Host "! ทำไอคอนไม่ได้ ($($_.Exception.Message))" -ForegroundColor Yellow
    Say "  เปิดเครื่องรับงานครั้งต่อไปได้โดยคลิกขวาที่ไฟล์ $Start → Run with PowerShell"
    return $false
  }
}
if (-not $env:ANVIL_INSTALL_NO_SHORTCUTS) {
  if (Try-Shortcut 'Desktop' 1) { Say 'ทำไอคอน "เปิดเครื่องรับงาน ANVIL" บนเดสก์ท็อปแล้ว' }
  if (Ask "ให้เครื่องรับงานเปิดเองทุกครั้งที่เปิดเครื่อง (ล็อกอิน Windows) ไหม?`n`nเปิดเองแล้วรับเฉพาะงานที่คุณสั่ง ปิดได้ทุกเมื่อด้วยการลบไอคอนในโฟลเดอร์ Startup") {
    if (Try-Shortcut 'Startup' 7) { Say 'ตั้งให้เปิดเองตอนเปิดเครื่องแล้ว' }
  }
}
# the team web opens this machine by itself when you press ▶ รัน (a link "anvil-worker://start", for this Windows
# user only: no administrator needed). Tests (ANVIL_WORKER_HOME) leave the machine they run on alone.
if (-not $env:ANVIL_WORKER_HOME) {
  try {
    $k = 'HKCU:\Software\Classes\anvil-worker'
    New-Item -Path "$k\shell\open\command" -Force | Out-Null
    Set-ItemProperty -Path $k -Name '(default)' -Value 'URL:ANVIL เครื่องรับงาน'
    Set-ItemProperty -Path $k -Name 'URL Protocol' -Value ''
    Set-ItemProperty -Path "$k\shell\open\command" -Name '(default)' -Value ("`"$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe`" -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$Start`" -Auto")
    Say 'ตั้งให้เว็บทีมเปิดเครื่องรับงานให้เองตอนกดรันแล้ว (เปิดแบบไม่มีหน้าต่าง ปิดเองเมื่อว่าง 10 นาที)'
  } catch { Write-Host "! ตั้งให้เว็บทีมเปิดเครื่องรับงานเองไม่ได้ ($($_.Exception.Message)) · ยังเปิดจากไอคอนได้" -ForegroundColor Yellow }
}

if ($env:ANVIL_INSTALL_STOP_BEFORE_START) { Say "หยุดก่อนเปิดเครื่องรับงาน (ทดสอบ) · เครื่องหัวหน้า: $Server"; exit 0 }   # tests
# ---------------------------------------------------------------- 6. join with the ticket and start
Step 'เปิดเครื่องรับงาน'
if (Test-Path $KeyFile) { Remove-Item $KeyFile -Force }   # this installer's ticket decides which machine is the member's
Say "รหัสจับคู่ของคุณ: $Code (ต้องตรงกับหน้าเว็บทีม) · หัวหน้าอนุมัติแล้วเครื่องเริ่มรับงานเอง"
Say 'ปิดหน้าต่างนี้ = หยุดรับงาน · ครั้งต่อไปกด ▶ รัน ในเว็บทีมแล้วเครื่องรับงานเปิดเอง (หรือเปิดจากไอคอน "เปิดเครื่องรับงาน ANVIL" บนเดสก์ท็อป)'
$env:PYTHONIOENCODING = 'utf-8'
$wargs = @((Join-Path $App 'run_worker.py'), '--server', $Spec, '--ticket', $Ticket, '--name', $pc, '--slots', '1', '--key-file', $KeyFile)
if ($env:ANVIL_INSTALL_IDLE_EXIT) { $wargs += @('--idle-exit', $env:ANVIL_INSTALL_IDLE_EXIT) }
# this window is the machine now: the team web's "open it" finds it open and does not start a second one
$pidFile = Join-Path $Dir 'worker.pid'
$line = ($wargs | ForEach-Object { '"' + $_ + '"' }) -join ' '
# 75 = it updated itself (⟳ อัพเดท, phase 7 item 130): open it again on the new files (the key file is there by then,
# so the ticket is not used again)
do {
  $p = Start-Process -FilePath $Py -ArgumentList $line -NoNewWindow -PassThru
  $null = $p.Handle
  Set-Content -Path $pidFile -Value $p.Id
  $p.WaitForExit()
  $rc = $p.ExitCode
  if ($rc -eq 75) { Say 'อัพเดทเครื่องรับงานแล้ว · กำลังเปิดใหม่ …' }
} while ($rc -eq 75)
Remove-Item $pidFile -ErrorAction SilentlyContinue
exit $rc
