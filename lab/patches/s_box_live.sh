#!/bin/sh
# (16 Dec, the owner: 'best is the external box') store the lived days of FINISHED lives (viewer/data/live/curriculum_<life>: frames + wavs) on the
# box as live/curriculum_<life>.tar, one life at a time, and check each by sha256 (the same tar stream hashed here and on the box). Nothing is
# deleted here: s_box_live_prune.sh removes the wavs of a life only after its OK line is in the log. Run from living-net-eval; gentle on the disk.
cd /app/workspace/living-net-eval || exit 1
LOG=/app/local/checks/box-live.log
sh box/box.sh mkdir live >> $LOG 2>&1 || true
for L in "$@"; do
  D=viewer/data/live/curriculum_$L
  [ -d "$D" ] || { echo "$(date -u +%H:%M) $L: no folder" >> $LOG; continue; }
  if grep -q "^OK $L " $LOG 2>/dev/null; then echo "$(date -u +%H:%M) $L: already stored" >> $LOG; continue; fi
  echo "$(date -u +%H:%M) $L: packing $(du -sm $D | cut -f1) MB" >> $LOG
  nice -n 10 ionice -c 3 sh box/box.sh pack "$D" "live/curriculum_$L" >> $LOG 2>&1 || { echo "FAIL $L pack" >> $LOG; exit 1; }
  H1=$(nice -n 10 ionice -c 3 tar -C "$D" -cf - . | sha256sum | cut -d' ' -f1)
  H2=$(sh box/box.sh sha "live/curriculum_$L.tar" 2>>$LOG)
  if [ -n "$H1" ] && [ "$H1" = "$H2" ]; then echo "OK $L $H1 $(date -u +%H:%M)" >> $LOG; else echo "FAIL $L sha here=$H1 box=$H2" >> $LOG; exit 1; fi
done
echo "ALLDONE $(date -u +%H:%M)" >> $LOG
