#!/bin/sh
# store the pre-compaction copy of life 4 (day 33) on the box, then check it (sha of the same tar stream here and there)
cd /app/workspace/living-net-eval
D=curriculum/life4-day33-before-compact
echo "$(date -u +%H:%M) packing"; sh box/box.sh pack $D saves/life4-day33-before-compact
L=$(tar -C $D -cf - . | sha256sum | cut -d' ' -f1); R=$(sh box/box.sh sha saves/life4-day33-before-compact.tar)
echo "local $L"; echo "box   $R"
[ "$L" = "$R" ] && echo "$(date -u +%H:%M) STORED AND CHECKED" || echo "$(date -u +%H:%M) MISMATCH: keep the local copy"
