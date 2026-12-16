#!/bin/sh
# handover_7a_to_7b.sh (2026-12-13): after life 7A has ended at a day end (its self saved), keep that self and set up the continuation folder.
# Run only when no run_life is alive. Everything stays under /app/local (never the workspace).
set -e
SRC=/app/local/runs/life7a; DST=/app/local/runs/life7b_cont; DAY=$(python3 -c "import json; print(json.load(open('$SRC/log.json'))['days'][-1]['day'])")
KEEP=/app/local/checks/life7a-keep/day$DAY
if ps -eo stat=,args= | grep 'school/run_life.py' | grep -v grep | grep -v '^Z' >/dev/null; then echo 'a life is living: not now'; exit 1; fi   # a finished run can linger as a zombie
mkdir -p $KEEP $DST
for f in self.pt home.json log.json mastery.json stage.json; do [ -f $SRC/$f ] && cp $SRC/$f $KEEP/$f; done
sha256sum $KEEP/self.pt $SRC/self.pt
cp $SRC/self.pt $DST/self.pt.part && mv $DST/self.pt.part $DST/self.pt
cp $SRC/home.json $DST/home.json; [ -f $SRC/mastery.json ] && cp $SRC/mastery.json $DST/mastery.json
rm -rf $DST/diary.part; cp -r $SRC/diary $DST/diary.part && mv $DST/diary.part $DST/diary
cmp $KEEP/self.pt $DST/self.pt && echo "handover ok: day $DAY kept in $KEEP, continuation folder $DST ready ($(du -sh $DST | cut -f1))"
