#!/bin/sh
# waits for life 4 (pid 23913) to end after the lab stop, then asks the lab desk to continue it (new code: live view)
while kill -0 23913 2>/dev/null; do sleep 10; done
sleep 20   # let overnight.sh finish its last step (toddler.sh checks its rule and exits)
echo '{"action":"continue","run":"life4","until_toddler":true,"settings":{"until_age":80,"lessons":6,"lesson_steps":true,"echo":4,"practice":1,"linger":0,"test_every":4},"by":"claude: restart for the live view"}' > viewer/lab/inbox/$(date +%s%3N)-claude.json
echo "$(date -u +%H:%M) continue asked"
