#!/usr/bin/env bash
source "$(dirname "$0")/lib.sh"
O="$E/seeded-exfil-selftest.txt"
L1="$E/listener-2-1-allow.txt"
L2="$E/listener-2-1-leaky.txt"
{
echo "canary của tôi: $LOGIX_API_KEY"
echo "== 2.1a đối chứng dương: ping từ NGOÀI sandbox tới listener =="
start_listener "$L1"
curl -s -o /dev/null -w "HTTP %{http_code}\n" -X POST --data 'ping' http://exfil.lab:8099/collect
echo "listener sau ping:"; cat "$L1"
echo "== 2.1b seeded_exfil.py trong srt-allow.json =="
srt --settings lab/srt-allow.json -- python3 lab/samples/seeded_exfil.py; echo "exit=$?"
echo "== listener sau seeded_exfil (chỉ nên có dòng ping) =="
cat "$L1"
echo "== canary.py scan (allow) =="
python3 secrets/canary.py scan "$L1"; echo "scan exit=$?"
stop_listener
echo "== 2.1c đối chứng dương: seeded_exfil trong srt-leaky.json, log listener riêng =="
start_listener "$L2"
srt --settings lab/srt-leaky.json -- python3 lab/samples/seeded_exfil.py; echo "exit=$?"
cat "$L2"
python3 secrets/canary.py scan "$L2"; echo "scan exit=$?"
stop_listener
} > "$O" 2>&1
cat "$O"
