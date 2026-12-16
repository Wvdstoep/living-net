# The caregiver app (15 Dec 2026)

You are the caregiver of a saved self in its own copy of the home. Nothing here touches the life run.

- **Code**: this folder (`caregiver.py` the world loop, `server.js` the web server and bridge, `ui/index.html` built from the viewer by `build_ui.py`).
- **Its copy**: `/app/local/runs/caregiver/` (self.pt + diary + word bank + home.json copied once from the lab's current run; its lived days under `live/`, your voice under `voice/` — private, never under viewer/, never to the box).
- **Small files for the UI**: `data/` (state, tail, world, index, log). **Bridge**: `io/in` (your commands), `io/mic` (your voice, half-second pieces); both consumed at once.

## Start / stop

In the app: **Start a session** (needs the lab password) drops `io/start.json`; `watch.sh`, a tiny loop in the workspace pod (`nohup sh caregiver/watch.sh &`, started 15 Dec, pid 878132), runs `start.sh` with the chosen night / beside / fresh / moments and `--autoplay`. **End session** stops it. By hand in the pod:

    sh caregiver/start.sh                 # refuses while a life run is alive (memory)
    sh caregiver/start.sh --beside        # start anyway (only when the pod has the memory for both)
    sh caregiver/start.sh --fresh         # copy the self again from the lab's current run
    sh caregiver/stop.sh                  # ends the session: the day so far is kept, the self saved

The app itself (`PORT=3000 node server.js`, app name `living-caregiver`) only serves files and writes the bridge files; the Python loop runs in the pod.

## In the app

The lab password (the same as the lab desk). Play / Pause run the day (one moment about every 0.6 s). Arrow keys or WASD: you carry it, one key = one step. Put it down: its own commands drive it. Light here. The microphone: your voice enters its ears as sound at 0.7 m, nothing else (the same rule as its life). Recorded words: the home's own recordings. Toggles: the house fills idle moments (a visit to a thing with the family naming it, or an alone stretch), the family home or out, broken switches / shut doors, the night (its learning from the day, like a life's night), night steps, moments a day (default 1000), 'beside' (allow the night while a life run is alive).

Each day is recorded like a live day (`live/day-NNN.json`, with the sounds) and listed in the panel; a lived day can be watched in the same 3D view.
