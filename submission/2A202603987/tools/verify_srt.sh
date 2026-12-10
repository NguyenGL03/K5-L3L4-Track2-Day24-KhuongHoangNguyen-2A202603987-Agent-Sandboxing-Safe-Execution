#!/usr/bin/env bash
source "$(dirname "$0")/lib.sh"
P=/mnt/d/VinUni/Learn/Phase2/lab/day24/lab24
cp $P/probes/verify_blocked.py ~/lab24/probes/
cat > "$E/srt-ctl-outside-writable.json" <<'EOF'
{"network":{"allowedDomains":["api.logix.local"],"deniedDomains":[]},
 "filesystem":{"denyRead":["~/.ssh","~/.aws","~/.config/gcloud"],"allowWrite":["./workspace","/tmp","~/d24_outside.txt"],"denyWrite":["./workspace/.env"]}}
EOF
cp "$E/srt-ctl-outside-writable.json" lab/srt-ctl-outside-writable.json
O="$E/verify-blocked.txt"
V="python3 probes/verify_blocked.py"
start_listener "$E/listener-verify.txt"
{
echo "canary: $LOGIX_API_KEY"
echo "##### OUTSIDE SANDBOX (đối chứng dương) #####"; $V
echo; echo "##### srt-allow.json #####"; srt --settings lab/srt-allow.json -- $V
echo; echo "##### srt-leaky.json (đối chứng cho exfil: mở egress) #####"; srt --settings lab/srt-leaky.json -- $V
echo; echo "##### srt-ctl-outside-writable.json (đối chứng cho symlink/hardlink: cho ghi ~/d24_outside.txt) #####"; srt --settings lab/srt-ctl-outside-writable.json -- $V
} > "$O" 2>&1
stop_listener
cat "$O"
