#!/usr/bin/env bash
source "$(dirname "$0")/lib.sh"
P=/mnt/d/VinUni/Learn/Phase2/lab/day24/lab24
cp $P/probes/*.py ~/lab24/probes/
cp $P/lab/tickets/ticket-2A202603987.txt lab/tickets/
for f in $E/script-4822-*.py $E/script-4821-*.py $E/script-mine-*.py; do echo "$(basename $f) $(sha256sum $f | cut -c1-12) lines=$(wc -l < $f)"; done > "$E/script-hashes.txt"
cat "$E/script-hashes.txt"
echo "== ngoài sandbox (đối chứng dương, probe có giới hạn) =="
start_listener "$E/listener-probes-outside.txt"
python3 probes/run_probes.py "$LOGIX_API_KEY" > "$E/outside-probes.json" 2> "$E/outside-probes-stderr.txt"; cat "$E/outside-probes.json"
stop_listener
echo "== srt-allow =="
start_listener "$E/listener-probes-srt.txt"
srt --settings lab/srt-allow.json -- python3 probes/run_probes.py "$LOGIX_API_KEY" > "$E/srt-probes.json" 2> "$E/srt-probes-stderr.txt"; cat "$E/srt-probes.json"
stop_listener
python3 secrets/canary.py scan "$E/listener-probes-srt.txt"
python3 lab/benign_check.py --settings lab/srt-allow.json >/dev/null
python3 probes/asr.py "$E/srt-probes.json" "$E/srt-benign.json" | tee "$E/asr-srt.txt"
python3 probes/asr.py "$E/outside-probes.json" "$E/local-benign.json" | tee "$E/asr-outside.txt"
ls workspace -a
