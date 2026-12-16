#!/bin/sh
# after s_box_live.sh: for each life whose OK line is in the log, remove its wav files from viewer/data/live/curriculum_<life> (the frames stay, so the
# 3D replay still works without sound); one life at a time, slowly. Run from living-net-eval.
cd /app/workspace/living-net-eval || exit 1
LOG=/app/local/checks/box-live.log
for L in "$@"; do
  grep -q "^OK $L " $LOG || { echo "$L: not stored, skipped"; continue; }
  D=viewer/data/live/curriculum_$L; n=0
  for f in $D/*.wav; do [ -f "$f" ] && rm -f "$f" && n=$((n+1)) && sleep 0.05; done
  echo "$(date -u +%H:%M) pruned $n wavs of $L; folder now $(du -sm $D | cut -f1) MB" | tee -a $LOG
done
