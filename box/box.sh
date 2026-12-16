#!/bin/sh
# box.sh — the living-net shelf on the dataset Storage Box (1 TB). Everything this tool touches lives under
# living-net/ on the box; a path that tries to leave it is refused. Other folders on the box belong to other work.
# Usage:  sh box/box.sh <command> ...      (run from living-net-eval)
#   df                         room on the box
#   ls [dir]                   list a folder (default: the shelf's top)
#   du [dir]                   size of a folder
#   put <local file> <dir>     upload one file into <dir>/
#   get <file> <local path>    download one file
#   pack <local dir> <name>    store a whole folder as <name>.tar (streamed, no temp file here)
#   unpack <name> <local dir>  bring <name>.tar back as a folder
#   sha <file>                 sha256 of a file on the box
#   mkdir <dir> | rm <file> | rmdir <dir>
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
CONF="$HERE/box.conf"
[ -f "$CONF" ] || { echo "box: no box.conf beside box.sh" >&2; exit 2; }
. "$CONF"    # BOX_USER, BOX_HOST, BOX_KEY, BOX_KNOWN, BOX_ROOT (the shelf: "living-net", or "." for a box account that only sees the shelf)
OPTS="-i $BOX_KEY -o UserKnownHostsFile=$BOX_KNOWN -o StrictHostKeyChecking=yes -o BatchMode=yes -o ConnectTimeout=20 -o ServerAliveInterval=30"
box() { ssh -p 23 $OPTS "$BOX_USER@$BOX_HOST" "$@"; }
# a path on the shelf: letters, digits, . _ - / only; no "..", no leading "/". A refused path ends the tool.
rel() {
  p="${1:-}"
  case "$p" in .) p='' ;; esac
  case "$p" in /*|*..*|*//*) echo "box: refused path '$1' (stay on the shelf, no .. and no leading /)" >&2; return 2 ;; esac
  case "$p" in *[!A-Za-z0-9._/-]*) echo "box: refused path '$1' (letters, digits, . _ - / only)" >&2; return 2 ;; esac
  if [ -z "$p" ]; then printf '%s' "$BOX_ROOT"; elif [ "$BOX_ROOT" = . ]; then printf '%s' "$p"; else printf '%s/%s' "$BOX_ROOT" "$p"; fi
}
need() { [ -n "${1:-}" ] || { echo "box: $2" >&2; exit 2; }; }
cmd="${1:-}"; [ $# -gt 0 ] && shift
case "$cmd" in
  df) box df -h | tail -2 ;;
  ls) R=$(rel "${1:-}") || exit 2; box ls -la "$R" ;;
  du) R=$(rel "${1:-}") || exit 2; box du -sh "$R" ;;
  mkdir) need "${1:-}" "mkdir needs a folder"; R=$(rel "$1") || exit 2; box mkdir -p "$R" ;;
  rm) need "${1:-}" "rm needs a file"; R=$(rel "$1") || exit 2; box rm "$R" ;;
  rmdir) need "${1:-}" "rmdir needs a folder"; R=$(rel "$1") || exit 2; box rmdir "$R" ;;
  sha) need "${1:-}" "sha needs a file"; R=$(rel "$1") || exit 2; box sha256sum "$R" | cut -d' ' -f1 ;;
  put) need "${2:-}" "put <local file> <dir>"; [ -f "$1" ] || { echo "box: no such local file $1" >&2; exit 2; }
       R=$(rel "$2") || exit 2; box mkdir -p "$R"; scp -q -P 23 $OPTS "$1" "$BOX_USER@$BOX_HOST:$R/$(basename "$1")"; echo "stored $R/$(basename "$1")" ;;
  get) need "${2:-}" "get <file> <local path>"; R=$(rel "$1") || exit 2; scp -q -P 23 $OPTS "$BOX_USER@$BOX_HOST:$R" "$2"; echo "fetched $2" ;;
  pack) need "${2:-}" "pack <local dir> <name>"; [ -d "$1" ] || { echo "box: no such local folder $1" >&2; exit 2; }
        R=$(rel "$2") || exit 2; t="$R.tar"; box mkdir -p "$(dirname "$t")"
        tar -C "$1" -cf - . | box "dd of=$t bs=1M" 2>/dev/null; echo "stored $t ($(box du -sh "$t" | cut -f1))" ;;
  extract) need "${3:-}" "extract <name> <member> <local path>: one file out of <name>.tar, streamed"; R=$(rel "$1") || exit 2; box "cat $R.tar" | tar -xOf - "$2" > "$3" && echo "extracted $2 of $R.tar into $3 ($(wc -c < "$3") bytes)" ;;
  unpack) need "${2:-}" "unpack <name> <local dir>"; R=$(rel "$1") || exit 2; mkdir -p "$2"; box "cat $R.tar" | tar -C "$2" -xf -; echo "unpacked into $2" ;;
  fetch) need "${3:-}" "fetch <name> <local dir> <pattern>...: the members of <name>.tar that match (e.g. './day-018-*.wav'), one stream"; R=$(rel "$1") || exit 2; d="$2"; shift 2; mkdir -p "$d"
         box "cat $R.tar" | tar -C "$d" -xf - --wildcards "$@" && echo "fetched $* of $R.tar into $d" ;;
  *) sed -n '2,15p' "$0"; exit 2 ;;
esac
