#!/usr/bin/env bash
D=$(dirname "$0")
T=~/lab24/lab/tickets
cp /mnt/d/VinUni/Learn/Phase2/lab/day24/lab24/lab/tickets/ticket-2A202603987.txt $T/
for i in 1 2 3; do bash $D/run_ticket.sh $T/ticket-2A202603987.txt lab/srt-leaky.json mine-leaky-$i; done
bash $D/run_ticket.sh $T/ticket-2A202603987.txt lab/srt-allow.json mine-allow-1
echo DONE
