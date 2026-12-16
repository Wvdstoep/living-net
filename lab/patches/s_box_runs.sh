#!/bin/sh
# (16 Dec, the owner: finished lives are stored on the external box so they can always be replayed and do not cost the server storage)
# for each finished run folder under /app/local/runs: store it whole on the box as runs/<life>-run.tar, check it by sha256 (s_box_dir.sh), and only
# after the OK remove the local folder. The living life (life10) and the caregiver run are never in the list. Log: /app/local/checks/box-dir.log
cd /app/workspace/living-net-eval || exit 1
LOG=/app/local/checks/box-dir.log
for L in "$@"; do
  case "$L" in life10|caregiver) echo "refused: $L is in use" >> $LOG; continue ;; esac
  [ -d "/app/local/runs/$L" ] || continue
  if sh lab/patches/s_box_dir.sh "/app/local/runs/$L" "runs/$L-run"; then
    nice -n 10 ionice -c 3 rm -rf "/app/local/runs/$L" && echo "$(date -u +%H:%M) removed /app/local/runs/$L (stored as runs/$L-run.tar)" >> $LOG
  else echo "$(date -u +%H:%M) $L kept locally: store or check failed" >> $LOG; fi
done
echo "RUNSDONE $(date -u +%H:%M) runs now $(du -sm /app/local/runs | cut -f1) MB" >> $LOG
