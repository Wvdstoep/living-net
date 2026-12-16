#!/bin/sh
# store one local folder on the box as <name>.tar and check it by sha256 (same tar stream hashed here and there). Nothing is deleted.
# usage: sh s_box_dir.sh <local dir> <box name without .tar>   (run from living-net-eval); log /app/local/checks/box-dir.log
cd /app/workspace/living-net-eval || exit 1
LOG=/app/local/checks/box-dir.log; D=$1; N=$2
[ -d "$D" ] || { echo "$(date -u +%H:%M) $N: no folder $D" >> $LOG; exit 1; }
if grep -q "^OK $N " $LOG 2>/dev/null; then echo "$(date -u +%H:%M) $N: already stored" >> $LOG; exit 0; fi
echo "$(date -u +%H:%M) $N: packing $D $(du -sm $D | cut -f1) MB" >> $LOG
nice -n 10 ionice -c 3 sh box/box.sh pack "$D" "$N" >> $LOG 2>&1 || { echo "FAIL $N pack" >> $LOG; exit 1; }
H1=$(nice -n 10 ionice -c 3 tar -C "$D" -cf - . | sha256sum | cut -d' ' -f1)
H2=$(sh box/box.sh sha "$N.tar" 2>>$LOG)
if [ -n "$H1" ] && [ "$H1" = "$H2" ]; then echo "OK $N $H1 $(date -u +%H:%M)" >> $LOG; else echo "FAIL $N sha here=$H1 box=$H2" >> $LOG; exit 1; fi
