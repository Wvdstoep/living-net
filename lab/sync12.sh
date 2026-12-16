#!/bin/sh
# sync12.sh: the files of living-net12 that differ from living-net11, plus the lab files named, into living-net-public/_sync12 (+ .tgz) for the GitHub clone
cd /app/workspace && rm -rf living-net-public/_sync12 living-net-public/_sync12.tgz
mkdir -p living-net-public/_sync12/living-net12 living-net-public/_sync12/lab/patches living-net-public/_sync12/lab/hf
for f in $(diff -rq living-net11 living-net12 -x __pycache__ -x '*.pyc' | grep -v "^Only in living-net11" | sed -n 's/^Files living-net11\/\(.*\) and .*/\1/p; s/^Only in living-net12\/\{0,1\}\(.*\): \(.*\)/\1\/\2/p' | sed 's#^/##'); do
  mkdir -p "living-net-public/_sync12/living-net12/$(dirname $f)"; cp "living-net12/$f" "living-net-public/_sync12/living-net12/$f"
done
cp living-net-eval/lab/patches/s2_openvocab_patch.py living-net-public/_sync12/lab/patches/
cp living-net-eval/lab/hf_upload.py living-net-eval/lab/LIFE12-NOTES.md living-net-eval/lab/BUILDLOG.md living-net-eval/lab/sync12.sh living-net-public/_sync12/lab/
cp living-net-eval/lab/hf/* living-net-public/_sync12/lab/hf/
find living-net-public/_sync12 -type f | sort | sed 's#living-net-public/_sync12/##'
cd living-net-public && tar czf _sync12.tgz _sync12 && sha256sum _sync12.tgz | cut -c1-64
