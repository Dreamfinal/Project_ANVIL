#!/bin/bash
# ANVIL: the AI tool's installer for a Mac (phase 7 item 189 step 5). toolkit.py puts the shared part that finds
# Python (anvil/python_find.sh) where its marker is; __MODE__ is setup (ติดตั้ง) or uninstall (ถอนการติดตั้ง).
# The member runs it in Terminal (a downloaded file is not opened by a double click):
#   bash <the file dragged in from the folder just unzipped> (Codex 22 Nov 2026: a second download unzips as
#   "ANVIL-AI-tool 2", so no fixed path)
# The same file for every member: their ticket is in เริ่ม.json beside it. Everything after Python is
# anvil_mcp.py --setup / --uninstall (the same on Windows).
set -u

MODE='__MODE__'
HERE="$(cd "$(dirname "$0")" && pwd)"   # the unzipped folder
AUTO="${ANVIL_INSTALL_YES:-}"           # tests: answer yes
PY_FOR='เครื่องมือ AI'                   # python_find.sh: what needs Python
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

[ -f "$HERE/anvil_mcp.py" ] || fail "ไม่เจอไฟล์ของชุดเครื่องมือในโฟลเดอร์นี้ ($HERE) · แตก zip ก่อน (ดับเบิลคลิกที่ zip) แล้วรันตัวติดตั้งในโฟลเดอร์ที่แตกออกมา"

__FIND_PYTHON__

if [ "$MODE" = "setup" ]; then
  step 'ติดตั้งเครื่องมือ AI'
  "$PY" "$HERE/anvil_mcp.py" --setup "$HERE"   # its questions come from this Terminal window
else
  step 'ถอนการติดตั้งเครื่องมือ AI'
  "$PY" "$HERE/anvil_mcp.py" --uninstall
fi
