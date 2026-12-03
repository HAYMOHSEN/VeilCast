#!/bin/bash
# Starts a 4K virtual desktop (Xvfb + Openbox + xcompmgr) and captures the Store screenshots in English and Arabic.
# usage: tools/screenshot_session.sh <out_dir>
set -e
OUT=${1:-StoreAssets/Screenshots}
D=:60
pkill -f "Xvfb $D" 2>/dev/null || true; sleep 0.5
Xvfb $D -screen 0 3840x2160x24 -nolisten tcp +extension Composite >/tmp/xvfb60.log 2>&1 &
sleep 1.5
DISPLAY=$D openbox >/tmp/openbox60.log 2>&1 &
sleep 1
DISPLAY=$D xcompmgr -n >/tmp/xcompmgr60.log 2>&1 &
sleep 0.5
HERE=$(cd "$(dirname "$0")/.." && pwd)
for L in ${LANGS:-en ar}; do
  DISPLAY=$D QT_SCALE_FACTOR=2 python3 "$HERE/tools/make_screenshots.py" $L "$OUT/$L"
done
pkill -f "Xvfb $D" || true
