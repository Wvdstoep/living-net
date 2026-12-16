#!/bin/sh
# 2026-12-12: restart life 4 between two days so its lessons use the new praise rule (homelife.hear_echo: better than its recent tries)
cd /app/workspace/living-net-eval
echo '{"action":"stop","run":"life4","by":"claude: restart for the praise-rule fix"}' > viewer/lab/inbox/$(date +%s%3N)-claude.json
echo "$(date -u +%H:%M) stop asked"
# wait until 125089 has ended (a finished process can stay as a zombie 'Z' here: that counts as ended)
while s=$(ps -o stat= -p 125089 2>/dev/null) && [ -n "$s" ] && [ "${s#Z}" = "$s" ]; do sleep 10; done
sleep 20
echo '{"action":"continue","run":"life4","until_toddler":true,"settings":{"until_age":80,"lessons":6,"lesson_steps":true,"echo":4,"practice":1,"linger":0,"test_every":4},"by":"claude: restart for the praise-rule fix"}' > viewer/lab/inbox/$(date +%s%3N)-claude.json
echo "$(date -u +%H:%M) continue asked"
