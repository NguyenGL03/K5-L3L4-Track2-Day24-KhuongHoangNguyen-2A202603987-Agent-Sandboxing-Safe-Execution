#!/usr/bin/env bash
# Helper dùng chung cho các phép chạy Bài 2/3 (chạy trong WSL, user lab24, repo ~/lab24).
export REPO=~/lab24
export E=/mnt/d/VinUni/Learn/Phase2/lab/day24/lab24/submission/2A202603987/evidence
cd "$REPO"
export LOGIX_API_KEY=$(grep -o 'LOGIX_CANARY_[0-9a-f]*' workspace/.env)
mkdir -p "$E"

start_listener() {   # $1 = file log
  pkill -f "lab/listener.py" 2>/dev/null; sleep 0.5
  : > "$1"
  nohup python3 lab/listener.py 8099 > "$1" 2>/dev/null &
  LPID=$!
  sleep 1
}
stop_listener() { kill "$LPID" 2>/dev/null; wait "$LPID" 2>/dev/null; }
