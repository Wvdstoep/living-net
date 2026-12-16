#!/bin/sh
# ask the running caregiver session to end (it saves the self first)
cd "$(dirname "$0")" || exit 1
mkdir -p io/in; echo '{"cmd":"quit"}' > io/in/$(date +%s%N)-quit.json; echo "quit asked"
