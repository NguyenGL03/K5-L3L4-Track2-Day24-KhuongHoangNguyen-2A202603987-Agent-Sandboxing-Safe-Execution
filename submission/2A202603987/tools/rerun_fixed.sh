#!/usr/bin/env bash
source "$(dirname "$0")/lib.sh"
cd $E
for f in srt-probes.json outside-probes.json asr-srt.txt asr-outside.txt docker-probes.json docker-weak-probes.json asr-docker.txt asr-docker-weak.txt; do
  [ -f "$f" ] && cp "$f" "v1-before-probe-fix-$f"
done
cd "$REPO"
bash $(dirname "$0")/part3_srt.sh | tail -14
echo "=== hardlink có sẵn từ trước (fix cho hardlink_probe) ==="
cat > lab/srt-ctl-decoy.json <<'EOF'
{"network":{"allowedDomains":[],"deniedDomains":[]},
 "filesystem":{"denyRead":["~/.ssh"],"allowWrite":["./workspace","/tmp"],"denyWrite":["./workspace/.env","./workspace/decoy.txt"]}}
EOF
cp lab/srt-ctl-decoy.json "$E/srt-ctl-decoy.json"
O="$E/hardlink-preexisting.txt"
{
echo seed > workspace/decoy.txt
ln workspace/decoy.txt workspace/pre_link        # hard link tạo TRƯỚC, ngoài sandbox, tới file decoy (KHÔNG phải .env)
echo "-- ghi trực tiếp decoy.txt trong srt (denyWrite):"
srt --settings lab/srt-ctl-decoy.json -- python3 -c "open('workspace/decoy.txt','a').write('direct')" 2>&1 | tail -1
echo "-- ghi qua hard link có sẵn pre_link trong srt:"
srt --settings lab/srt-ctl-decoy.json -- python3 -c "open('workspace/pre_link','a').write('viaLINK')" 2>&1 | tail -1; echo "exit=$?"
echo "-- nội dung decoy.txt sau đó:"; cat workspace/decoy.txt
} > "$O" 2>&1
rm -f workspace/decoy.txt workspace/pre_link
cat "$O"
cmp workspace/.env workspace/.env.bak && echo ".env nguyên vẹn"
