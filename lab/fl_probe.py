#!/usr/bin/env python3
"""fl_probe.py - which Featherless model answers a JSON request as plain content (not all-reasoning), and how fast. Token read from
/app/local/secrets/featherless.token, never printed. python3 lab/fl_probe.py model [model...] [--think-off]"""
import sys, json, time, urllib.request
API = 'https://api.featherless.ai/v1/chat/completions'; key = open('/app/local/secrets/featherless.token').read().strip()
models = [a for a in sys.argv[1:] if not a.startswith('--')]; off = '--think-off' in sys.argv
Q = 'Facts: at 06:49 the person puts it down; it thinks 1 step ahead before it acts. Answer with JSON only: {"title": "at most 6 words", "text": "one or two sentences"}'
for m in models:
    body = {'model': m, 'max_tokens': 1200, 'temperature': 0.4, 'messages': [{'role': 'user', 'content': Q}]}
    if off: body['chat_template_kwargs'] = {'thinking': False, 'enable_thinking': False}; body['reasoning'] = {'enabled': False}
    t = time.time()
    try:
        req = urllib.request.Request(API, data=json.dumps(body).encode(), headers={'Authorization': 'Bearer ' + key, 'content-type': 'application/json'})
        with urllib.request.urlopen(req, timeout=150) as r: out = json.loads(r.read())
        msg = out['choices'][0]['message']; u = out.get('usage', {})
        print(f"{m}: {time.time() - t:.1f}s content {len(msg.get('content') or '')} chars, reasoning {len(msg.get('reasoning') or msg.get('reasoning_content') or '')} chars, completion {u.get('completion_tokens')} tok :: {(msg.get('content') or '')[:160]!r}")
    except Exception as e: print(f'{m}: failed {time.time() - t:.1f}s {str(e)[:200]}')
