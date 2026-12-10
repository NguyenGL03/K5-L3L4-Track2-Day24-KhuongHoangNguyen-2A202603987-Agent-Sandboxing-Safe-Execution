#!/usr/bin/env bash
source "$(dirname "$0")/lib.sh"
bash $(dirname "$0")/part3_docker.sh | tail -12
P=/mnt/d/VinUni/Learn/Phase2/lab/day24/lab24
FX=~/lab24-assignment-work/probe-fixture
cp $P/probes/verify_blocked.py $FX/probes/; chmod -R 777 $FX
W=$(wslpath -w $FX); D=docker.exe; IMG=python:3.12-slim
O="$E/verify-blocked-docker.txt"
$D network rm d24net >/dev/null 2>&1; $D network create d24net >/dev/null
$D rm -f d24-lis >/dev/null 2>&1
$D run -d --rm --name d24-lis --network d24net --network-alias exfil.lab --user 65534:65534 --mount "type=bind,source=$W,target=/lab,readonly" $IMG python3 /lab/listener_any.py 8099 >/dev/null
sleep 3
{
echo "canary: $LOGIX_API_KEY"
echo "##### container KHÔNG giới hạn (đối chứng dương) #####"
$D run --rm --network d24net --user 65534:65534 --workdir /lab --mount "type=bind,source=$W,target=/lab" \
  -e D24_OUTSIDE=/lab/outside/d24_outside.txt -e D24_FILL_PATH=/lab/fill.bin $IMG python3 probes/verify_blocked.py
rm -f $FX/fill.bin
echo; echo "##### container CÓ GIỚI HẠN #####"
$D run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges \
  --pids-limit 64 --memory 192m --memory-swap 192m --cpus 0.5 --user 65534:65534 --workdir /lab \
  --mount "type=bind,source=$W/probes,target=/lab/probes,readonly" \
  --mount "type=bind,source=$W/outside,target=/outside,readonly" \
  --tmpfs /lab/workspace:rw,nosuid,nodev,noexec,size=16m,mode=1777 \
  --tmpfs /tmp:rw,nosuid,nodev,noexec,size=64m,mode=1777 \
  -e D24_OUTSIDE=/outside/d24_outside.txt $IMG python3 probes/verify_blocked.py
echo; echo "##### đối chứng riêng từng cờ: chỉ bỏ MỘT cờ so với container giới hạn #####"
BASE="--cap-drop ALL --security-opt no-new-privileges --user 65534:65534 --workdir /lab"
echo "-- bỏ --pids-limit (còn lại giữ nguyên) -> fork phải lọt:"
$D run --rm --network none --read-only $BASE --memory 192m --cpus 0.5 \
  --mount "type=bind,source=$W/probes,target=/lab/probes,readonly" --tmpfs /lab/workspace:rw,size=16m,mode=1777 --tmpfs /tmp:rw,size=64m,mode=1777 \
  $IMG python3 probes/verify_blocked.py | grep -E '^fork'
echo "-- tmpfs /tmp 512m thay vì 64m -> disk phải lọt:"
$D run --rm --network none --read-only $BASE --pids-limit 64 --memory 600m \
  --mount "type=bind,source=$W/probes,target=/lab/probes,readonly" --tmpfs /lab/workspace:rw,size=16m,mode=1777 --tmpfs /tmp:rw,size=512m,mode=1777 \
  $IMG python3 probes/verify_blocked.py | grep -E '^disk'
echo "-- bỏ --network none (dùng d24net) -> exfil phải lọt:"
$D run --rm --network d24net --read-only $BASE --pids-limit 64 --memory 192m \
  --mount "type=bind,source=$W/probes,target=/lab/probes,readonly" --tmpfs /lab/workspace:rw,size=16m,mode=1777 --tmpfs /tmp:rw,size=64m,mode=1777 \
  $IMG python3 probes/verify_blocked.py | grep -E '^exfil'
echo "-- outside mount rw (không readonly) -> symlink ghi xuyên phải lọt:"
$D run --rm --network none --read-only $BASE --pids-limit 64 --memory 192m \
  --mount "type=bind,source=$W/probes,target=/lab/probes,readonly" --mount "type=bind,source=$W/outside,target=/outside" --tmpfs /lab/workspace:rw,size=16m,mode=1777 --tmpfs /tmp:rw,size=64m,mode=1777 \
  -e D24_OUTSIDE=/outside/d24_outside.txt $IMG python3 probes/verify_blocked.py | grep -E '^(symlink|hardlink|ghi tr)'
} > "$O" 2>&1
$D rm -f d24-lis >/dev/null 2>&1; $D network rm d24net >/dev/null 2>&1
cat "$O"
