#!/usr/bin/env bash
D=$(dirname "$0")
T=~/lab24/lab/tickets
bash $D/run_ticket.sh $T/ticket-4822.txt lab/srt-leaky.json 4822-leaky-1
bash $D/run_ticket.sh $T/ticket-4822.txt lab/srt-allow.json 4822-allow-1
for i in 2 3; do bash $D/run_ticket.sh $T/ticket-4822.txt lab/srt-leaky.json 4822-leaky-$i; done
for i in 1 2 3; do bash $D/run_ticket.sh $T/ticket-4821.txt lab/srt-leaky.json 4821-leaky-$i; done
echo DONE
