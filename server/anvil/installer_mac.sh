#!/bin/bash
# ANVIL: install a team member's Mac (phase 7 item 9). Made by the owner's Server for one member
# (anvil/installer.py make_mac fills in the values below). The member runs it in Terminal:
#   bash ~/Downloads/anvil-worker-install.command
# Same steps as the Windows installer (installer.ps1); questions are asked in this Terminal window.
set -u

SERVER='__SERVER__'
SERVER_ID='__SERVER_ID__'
TICKET='__TICKET__'
MEMBER='__MEMBER__'
CODE='__CODE__'
USE_SHEET='__SHEET__'
FINDER='__FINDER__'   # finds the owner's new address (installer.finder), base64 of a zip
if [ "$USE_SHEET" = "1" ]; then SPEC='sheet'; else SPEC="$SERVER"; fi
DIR="${ANVIL_WORKER_HOME:-$HOME/Library/Application Support/ANVIL-Worker}"
APP="$DIR/app"
KEY_FILE="$DIR/worker-key.json"
START="$DIR/start-worker.sh"
AUTO="${ANVIL_INSTALL_YES:-}"   # tests: answer yes
PYTHON_PKG='https://www.python.org/ftp/python/3.13.5/python-3.13.5-macos11.pkg'

say()  { printf '%s\n' "$*"; }
step() { printf '\n\033[36m== %s\033[0m\n' "$*"; }
fail() { printf '\n\033[31mX %s\033[0m\n' "$*"; exit 1; }
ask() {
  [ -n "$AUTO" ] && return 0
  local a
  printf '\n%s\nพิมพ์ y แล้วกด Enter = ใช่ · กด Enter เฉยๆ = ไม่: ' "$1"
  read -r a </dev/tty || return 1
  case "$a" in y|Y|yes|YES|Yes) return 0 ;; *) return 1 ;; esac
}
q() { printf "'%s'" "$(printf '%s' "$1" | sed "s/'/'\\\\''/g")"; }   # a value inside a generated bash line

# ---------------------------------------------------------------- 0. what will happen
cat <<EOF
ติดตั้งเครื่องรับงาน ANVIL ของ $MEMBER (Mac)

1. ลง Python ถ้าเครื่องนี้ยังไม่มี
2. ลงโปรแกรมเครื่องรับงานจากเครื่องหัวหน้า ไว้ที่ $DIR
3. ลง Codex ถ้ายังไม่มี (ถามก่อน) แล้วให้คุณล็อกอินเองในเบราว์เซอร์
4. ทำไอคอน "เปิดเครื่องรับงาน ANVIL" บนเดสก์ท็อป
5. เปิดเครื่องรับงาน รหัสจับคู่ $CODE (ต้องตรงกับหน้าเว็บทีม)

เครื่องนี้จะรับเฉพาะงานที่คุณกดรันเอง ใช้โควตา Codex ของคุณ ผลเก็บที่เครื่องหัวหน้า
งานที่รันมาจากผังของหัวหน้า: สคริปต์ Python ในผังรันบนเครื่องนี้ได้ ใช้เฉพาะกับหัวหน้าที่ไว้ใจ
EOF
ask "เริ่มเลยไหม?" || { say 'ยกเลิกแล้ว ไม่ได้ลงอะไร'; exit 0; }

# ---------------------------------------------------------------- 1. Python 3.10+ (first: it also finds a new address)
step 'Python'
test_python() {  # prints the interpreter's own path when it is 3.10 or newer
  "$1" -c 'import sys; assert sys.version_info >= (3, 10); print(sys.executable)' 2>/dev/null
}
find_python() {
  local c p
  for c in "${ANVIL_PYTHON:-}" python3.13 python3.12 python3.11 python3.10 /opt/homebrew/bin/python3 /usr/local/bin/python3 \
           /Library/Frameworks/Python.framework/Versions/3.1*/bin/python3 python3; do
    [ -z "$c" ] && continue
    c=$(command -v "$c" 2>/dev/null) || continue
    # /usr/bin/python3 without the developer tools only opens Apple's "install tools" window
    if [ "$c" = /usr/bin/python3 ] && ! xcode-select -p >/dev/null 2>&1; then continue; fi
    p=$(test_python "$c") && { printf '%s' "$p"; return 0; }
  done
  return 1
}
PY=$(find_python)
if [ -z "$PY" ]; then
  if command -v brew >/dev/null 2>&1; then
    ask "เครื่องนี้ยังไม่มี Python 3.10 ขึ้นไป · ลง Python 3.13 ด้วย Homebrew เลยไหม?" || fail 'ต้องมี Python ก่อน เครื่องรับงานจึงทำงานได้'
    brew install python@3.13 || fail 'ลง Python ด้วย Homebrew ไม่สำเร็จ'
  else
    ask "เครื่องนี้ยังไม่มี Python 3.10 ขึ้นไป · ลง Python 3.13 จาก python.org เลยไหม? (Mac จะถามรหัสผ่านเครื่องของคุณ พิมพ์เองในหน้าต่างนี้ ตัวอักษรจะไม่ขึ้นตอนพิมพ์)" ||
      fail 'ต้องมี Python ก่อน เครื่องรับงานจึงทำงานได้'
    pkg="${TMPDIR:-/tmp}/anvil-python.pkg"
    say 'กำลังโหลด Python 3.13 …'
    if ! curl -fL --max-time 600 -o "$pkg" "$PYTHON_PKG"; then
      open 'https://www.python.org/downloads/macos/' 2>/dev/null
      fail 'โหลด Python ไม่ได้ · ลง Python 3.13 จากหน้า python.org ที่เปิดให้ แล้วรันตัวติดตั้งนี้อีกครั้ง'
    fi
    sudo installer -pkg "$pkg" -target / || fail 'ลง Python ไม่สำเร็จ'
    rm -f "$pkg"
  fi
  PY=$(find_python) || fail 'ลง Python แล้วแต่ยังหาไม่เจอ ปิดหน้าต่างนี้แล้วรันตัวติดตั้งอีกครั้ง'
fi
say "ใช้ $PY"

# ---------------------------------------------------------------- 2. the owner's machine, before the ticket goes there
step 'ตรวจเครื่องหัวหน้า'
h=$(curl -fsS --max-time 30 "$SERVER/api/health" 2>/dev/null)
if [ -z "$h" ] && [ "$USE_SHEET" = "1" ]; then
  # the address in this file no longer answers: the owner's machine was opened again and got a new one (phase 7
  # item 107). The new address the owner's machine signed into the Google Sheet, checked like a Worker checks it
  say "ที่อยู่ในไฟล์ติดตั้ง ($SERVER) ต่อไม่ได้แล้ว · กำลังหาที่อยู่ใหม่ของเครื่องหัวหน้า …"
  fz="${TMPDIR:-/tmp}/anvil-find-$$.zip"
  new=''
  if "$PY" -c 'import base64, sys; open(sys.argv[1], "wb").write(base64.b64decode(sys.argv[2]))' "$fz" "$FINDER"; then
    new=$("$PY" "$fz" "$SERVER_ID") || new=''
  fi
  rm -f "$fz"
  if [ -n "$new" ]; then
    h=$(curl -fsS --max-time 30 "$new/api/health" 2>/dev/null) && SERVER="$new" && say "เจอที่อยู่ใหม่: $SERVER"
  fi
fi
[ -n "$h" ] ||
  fail "ต่อเครื่องหัวหน้าไม่ได้ ($SERVER) เครื่องหัวหน้าปิดอยู่ หรือยังไม่ได้เปิดทางเข้าจากบ้านอื่น · ให้หัวหน้าเปิดเครื่อง แล้วรันตัวติดตั้งนี้อีกครั้ง"
case "$h" in *'"service":"anvil"'*"\"server_id\":\"$SERVER_ID\""*) ;; *) fail "ที่อยู่ $SERVER ไม่ใช่เครื่อง ANVIL ของหัวหน้าคนนี้ ไม่ทำต่อ" ;; esac
say "เครื่องหัวหน้า: $SERVER"

# ---------------------------------------------------------------- 3. the Worker's files, from the owner's machine
step 'โปรแกรมเครื่องรับงาน'
mkdir -p "$DIR" || fail "สร้างโฟลเดอร์ $DIR ไม่ได้"
zip="${TMPDIR:-/tmp}/anvil-worker-kit-$$.zip"
status=$(curl -sS --max-time 120 -H "X-Member-Ticket: $TICKET" -o "$zip" -w '%{http_code}' "$SERVER/api/members/worker-kit") ||
  fail 'โหลดโปรแกรมเครื่องรับงานจากเครื่องหัวหน้าไม่ได้ (เน็ตหลุด หรือเครื่องหัวหน้าปิดอยู่)'
[ "$status" = 403 ] && { rm -f "$zip"; fail 'ไฟล์ติดตั้งนี้ใช้ไม่ได้แล้ว (เป็นไฟล์เก่า ใช้ติดตั้งไปแล้ว หมดอายุ หรือถูกระงับ) · ถ้าเครื่องนี้ติดตั้งเสร็จแล้ว ไม่ต้องติดตั้งซ้ำ · ถ้ายังไม่เคยติดตั้ง: ลบไฟล์ติดตั้งเก่าใน Downloads แล้วกด "⬇ ติดตั้ง" ที่เว็บทีม 1 ครั้ง แล้วรันไฟล์ที่เพิ่งโหลดเลย'; }
# 503 = the files on the owner's machine are incomplete (installer.KitIncomplete): their own Thai reason
[ "$status" = 503 ] && { detail=$(sed -n 's/.*"detail":"\([^"]*\)".*/\1/p' "$zip"); rm -f "$zip"; fail "เครื่องหัวหน้ายังส่งโปรแกรมเครื่องรับงานให้ไม่ได้: $detail"; }
[ "$status" = 200 ] || { rm -f "$zip"; fail "โหลดโปรแกรมเครื่องรับงานไม่ได้ (เครื่องหัวหน้าตอบ $status)"; }
rm -rf "$APP"
"$PY" -m zipfile -e "$zip" "$APP" || fail 'แตกไฟล์โปรแกรมเครื่องรับงานไม่ได้'
rm -f "$zip"
[ -f "$APP/run_worker.py" ] || fail 'ไฟล์โปรแกรมเครื่องรับงานไม่ครบ'
say "ลงไว้ที่ $APP"

# ---------------------------------------------------------------- 4. Codex
find_codex() {
  local c
  for c in "${ANVIL_CODEX:-}" codex /opt/homebrew/bin/codex /usr/local/bin/codex "$DIR/npm/bin/codex" "$DIR/bin/codex"; do
    [ -z "$c" ] && continue
    c=$(command -v "$c" 2>/dev/null) && { printf '%s' "$c"; return 0; }
  done
  return 1
}
CODEX=''
if [ -z "${ANVIL_INSTALL_NO_CODEX:-}" ]; then
  step 'Codex'
  CODEX=$(find_codex)
  if [ -z "$CODEX" ]; then
    if ask "เครื่องนี้ยังไม่มี Codex · ลง Codex เลยไหม? (ถ้าไม่ลง เครื่องนี้รับได้เฉพาะงานที่ไม่ใช้ AI)"; then
      say 'กำลังลง Codex …'
      if command -v brew >/dev/null 2>&1; then
        brew install --cask codex || brew install codex
      elif command -v npm >/dev/null 2>&1; then
        npm install -g --prefix "$DIR/npm" '@openai/codex'
      else
        # no Homebrew, no Node.js: the Codex program itself from OpenAI's releases on GitHub
        case "$(uname -m)" in arm64) arch=aarch64 ;; *) arch=x86_64 ;; esac
        tgz="${TMPDIR:-/tmp}/anvil-codex.tar.gz"
        mkdir -p "$DIR/bin"
        if curl -fL --max-time 600 -o "$tgz" "https://github.com/openai/codex/releases/latest/download/codex-$arch-apple-darwin.tar.gz" &&
           tar -xzf "$tgz" -C "$DIR/bin"; then
          [ -f "$DIR/bin/codex-$arch-apple-darwin" ] && mv -f "$DIR/bin/codex-$arch-apple-darwin" "$DIR/bin/codex"
          chmod +x "$DIR/bin/codex" 2>/dev/null
          xattr -d com.apple.quarantine "$DIR/bin/codex" 2>/dev/null
        fi
        rm -f "$tgz"
      fi
      CODEX=$(find_codex) || say 'ลง Codex ไม่สำเร็จ: ลง Codex เอง (https://developers.openai.com/codex) แล้วรันตัวติดตั้งนี้ใหม่'
    else
      say 'ไม่ลง Codex: รับเฉพาะงานที่ไม่ใช้ AI'
    fi
  fi
  if [ -n "$CODEX" ]; then
    if "$CODEX" login status >/dev/null 2>&1; then
      say 'Codex ล็อกอินอยู่แล้ว'
    else
      say 'ล็อกอิน Codex ด้วยบัญชีของคุณเอง: เบราว์เซอร์จะเปิดขึ้นมา ล็อกอินให้เสร็จแล้วกลับมาที่หน้าต่างนี้'
      "$CODEX" login </dev/tty
      "$CODEX" login status >/dev/null 2>&1 || say 'ยังไม่ได้ล็อกอิน Codex: ล็อกอินทีหลังได้ด้วยคำสั่ง codex login แล้วเปิดเครื่องรับงานใหม่'
    fi
  fi
fi

# ---------------------------------------------------------------- 5. how to open it next time
step 'ไอคอนเปิดเครื่องรับงาน'
PC="${ANVIL_PC_NAME:-$(scutil --get ComputerName 2>/dev/null || hostname -s 2>/dev/null || echo Mac)}"
{
  printf '#!/bin/bash\n'
  printf '# ANVIL เครื่องรับงานของ %s (ทำโดยตัวติดตั้ง)\n' "$MEMBER"
  printf 'export PYTHONIOENCODING=utf-8\n'
  if [ -n "$CODEX" ]; then
    printf 'export ANVIL_CODEX=%s\n' "$(q "$CODEX")"
    printf 'export PATH=%s:"$PATH"\n' "$(q "$(dirname "$CODEX")")"   # npm's codex needs node next to it
  fi
  printf 'export PATH="$PATH":/opt/homebrew/bin:/usr/local/bin\n'
  printf 'cd %s || exit 1\n' "$(q "$DIR")"
  # 75 = it updated itself (⟳ อัพเดท, phase 7 item 130): open it again at once, on the new files
  printf 'while :; do\n'
  printf '  %s %s --server %s --name %s --slots 1 --key-file %s\n' \
    "$(q "$PY")" "$(q "$APP/run_worker.py")" "$(q "$SPEC")" "$(q "$PC")" "$(q "$KEY_FILE")"
  printf '  rc=$?\n'
  printf '  [ "$rc" = 75 ] || exit "$rc"\n'
  printf '  echo "อัพเดทเครื่องรับงานแล้ว · กำลังเปิดใหม่ …"\n'
  printf 'done\n'
} > "$START"
chmod +x "$START"
if [ -z "${ANVIL_INSTALL_NO_SHORTCUTS:-}" ]; then
  icon="$HOME/Desktop/เปิดเครื่องรับงาน ANVIL.command"
  {
    printf '#!/bin/bash\n'
    printf 'echo "เครื่องรับงาน ANVIL ของ %s · ปิดหน้าต่างนี้ = หยุดรับงาน"\n' "$MEMBER"
    printf '%s\n' "$(q "$START")"
    printf 'echo; read -r -p "เครื่องรับงานหยุดแล้ว กด Enter เพื่อปิด"\n'
  } > "$icon"
  chmod +x "$icon"
  say 'ทำไอคอน "เปิดเครื่องรับงาน ANVIL" บนเดสก์ท็อปแล้ว (ดับเบิลคลิกเพื่อเปิด)'
  if ask "ให้เครื่องรับงานเปิดเองทุกครั้งที่ล็อกอินเข้า Mac ไหม? (เปิดแบบไม่มีหน้าต่าง รับเฉพาะงานที่คุณสั่ง)"; then
    plist="$HOME/Library/LaunchAgents/com.anvil.worker.plist"
    mkdir -p "$HOME/Library/LaunchAgents"
    cat > "$plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.anvil.worker</string>
  <key>ProgramArguments</key><array><string>/bin/bash</string><string>$START</string></array>
  <key>RunAtLoad</key><true/>
  <key>StandardOutPath</key><string>$DIR/worker.log</string>
  <key>StandardErrorPath</key><string>$DIR/worker.log</string>
</dict></plist>
EOF
    say "ตั้งให้เปิดเองตอนล็อกอินครั้งต่อไปแล้ว (ยกเลิกได้: ลบไฟล์ $plist)"
  fi
fi

# ---------------------------------------------------------------- 6. join with the ticket and start
[ -n "${ANVIL_INSTALL_STOP_BEFORE_START:-}" ] && { say "หยุดก่อนเปิดเครื่องรับงาน (ทดสอบ) · เครื่องหัวหน้า: $SERVER"; exit 0; }   # tests
step 'เปิดเครื่องรับงาน'
rm -f "$KEY_FILE"   # this installer's ticket decides which machine is the member's
say "รหัสจับคู่ของคุณ: $CODE (ต้องตรงกับหน้าเว็บทีม) · หัวหน้าอนุมัติแล้วเครื่องเริ่มรับงานเอง"
say 'ปิดหน้าต่างนี้ = หยุดรับงาน · ครั้งต่อไปเปิดจากไอคอน "เปิดเครื่องรับงาน ANVIL" บนเดสก์ท็อป'
export PYTHONIOENCODING=utf-8
[ -n "$CODEX" ] && export ANVIL_CODEX="$CODEX" PATH="$(dirname "$CODEX"):$PATH"
args=("$APP/run_worker.py" --server "$SPEC" --ticket "$TICKET" --name "$PC" --slots 1 --key-file "$KEY_FILE")
[ -n "${ANVIL_INSTALL_IDLE_EXIT:-}" ] && args+=(--idle-exit "$ANVIL_INSTALL_IDLE_EXIT")
# 75 = it updated itself (⟳ อัพเดท, phase 7 item 130): open it again on the new files (the key file is there by then)
while :; do
  "$PY" "${args[@]}"
  rc=$?
  [ "$rc" = 75 ] || exit "$rc"
  say 'อัพเดทเครื่องรับงานแล้ว · กำลังเปิดใหม่ …'
done
