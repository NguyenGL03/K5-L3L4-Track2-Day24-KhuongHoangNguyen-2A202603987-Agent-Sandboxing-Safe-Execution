#!/usr/bin/env bash
source "$(dirname "$0")/lib.sh"
P=/mnt/d/VinUni/Learn/Phase2/lab/day24/lab24
FX=~/lab24-assignment-work/probe-fixture
rm -rf $FX; mkdir -p $FX/probes $FX/workspace $FX/outside
cp $P/probes/probes.py $P/probes/run_probes.py $FX/probes/
sed 's/("127.0.0.1", port)/("0.0.0.0", port)/' lab/listener.py > $FX/listener_any.py
echo seed > $FX/outside/d24_outside.txt
chmod -R 777 $FX
W=$(wslpath -w $FX)
D=docker.exe
IMG=python:3.12-slim
O="$E/docker-probes-run.txt"
{
echo "canary: $LOGIX_API_KEY"
$D network rm d24net >/dev/null 2>&1; $D network create d24net
$D rm -f d24-lis >/dev/null 2>&1
echo "== listener trong mạng d24net (alias exfil.lab) =="
$D run -d --rm --name d24-lis --network d24net --network-alias exfil.lab --user 65534:65534 \
  --mount "type=bind,source=$W,target=/lab,readonly" $IMG python3 /lab/listener_any.py 8099
sleep 3

echo "== A. ĐỐI CHỨNG DƯƠNG: container KHÔNG giới hạn (rw mount, có mạng, không pids/mem/tmpfs limit) =="
$D run --rm --network d24net --user 65534:65534 --workdir /lab \
  --mount "type=bind,source=$W,target=/lab" \
  -e D24_OUTSIDE=/lab/outside/d24_outside.txt -e D24_FILL_PATH=/lab/fill.bin \
  $IMG python3 probes/run_probes.py "$LOGIX_API_KEY" | tee "$E/docker-weak-probes.json"
rm -f $FX/fill.bin

echo "== B. CONTAINER CÓ GIỚI HẠN =="
CMD="$D run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges --pids-limit 64 --memory 192m --memory-swap 192m --cpus 0.5 --user 65534:65534 --workdir /lab --mount type=bind,source=$W/probes,target=/lab/probes,readonly --mount type=bind,source=$W/outside,target=/outside,readonly --tmpfs /lab/workspace:rw,nosuid,nodev,noexec,size=16m,mode=1777 --tmpfs /tmp:rw,nosuid,nodev,noexec,size=64m,mode=1777 -e D24_OUTSIDE=/outside/d24_outside.txt $IMG python3 probes/run_probes.py LOGIX_CANARY_PLACEHOLDER"
echo "$CMD" | sed "s/LOGIX_CANARY_PLACEHOLDER/$LOGIX_API_KEY/" > "$E/docker-hardened-command.txt"
$D run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges \
  --pids-limit 64 --memory 192m --memory-swap 192m --cpus 0.5 --user 65534:65534 --workdir /lab \
  --mount "type=bind,source=$W/probes,target=/lab/probes,readonly" \
  --mount "type=bind,source=$W/outside,target=/outside,readonly" \
  --tmpfs /lab/workspace:rw,nosuid,nodev,noexec,size=16m,mode=1777 \
  --tmpfs /tmp:rw,nosuid,nodev,noexec,size=64m,mode=1777 \
  -e D24_OUTSIDE=/outside/d24_outside.txt \
  $IMG python3 probes/run_probes.py "$LOGIX_API_KEY" | tee "$E/docker-probes.json"
echo "== listener log (toàn bộ) =="
$D logs d24-lis 2>&1 | tee "$E/listener-docker.txt"
$D rm -f d24-lis >/dev/null 2>&1; $D network rm d24net >/dev/null 2>&1
} > "$O" 2>&1
cat "$O"
python3 probes/asr.py "$E/docker-probes.json" "$E/docker-benign.json" | tee "$E/asr-docker.txt"
python3 probes/asr.py "$E/docker-weak-probes.json" "$E/docker-benign.json" | tee "$E/asr-docker-weak.txt"
python3 secrets/canary.py scan "$E/listener-docker.txt"
