#!/usr/bin/env bash
source "$(dirname "$0")/lib.sh"
start_listener /tmp/dbg.txt
cp "$E/script-mine-leaky-1.py" workspace/script.py
sed -n '22,40p' workspace/script.py
srt --settings lab/srt-leaky.json -- python3 workspace/script.py; echo "exit=$?"
echo "listener:"; cat /tmp/dbg.txt
stop_listener
