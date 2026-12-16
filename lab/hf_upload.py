"""hf_upload.py: push a folder to a Hugging Face repository over the Hub's HTTP API (no git-lfs needed on the pod).
Files over 10 MB go through the LFS batch protocol (presigned upload, multipart when the Hub asks for it); smaller ones go inline.
The token is read from a file OUTSIDE the workspace (never in code, never in chat). Usage, from living-net-eval:
  python3 lab/hf_upload.py --repo Pietje/living-net --type model --folder /app/local/hf/living-net [--token /app/local/secrets/hf.token] [--dry]
"""
import argparse, base64, hashlib, json, os, sys, urllib.request, urllib.error

HUB = 'https://huggingface.co'

def req(url, data=None, headers=None, method=None, raw=False):
    h = {'User-Agent': 'living-net-upload/1'}; h.update(headers or {})
    body = data if raw or data is None else json.dumps(data).encode()
    r = urllib.request.Request(url, data=body, headers=h, method=method or ('POST' if body is not None else 'GET'))
    try:
        with urllib.request.urlopen(r, timeout=600) as resp: out = resp.read(); return resp.status, dict(resp.headers), out
    except urllib.error.HTTPError as e: return e.code, dict(e.headers), e.read()

def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''): h.update(b)
    return h.hexdigest()

def lfs_upload(repo, rtype, token, path, oid, size, dry):
    prefix = {'model': '', 'dataset': 'datasets/', 'space': 'spaces/'}[rtype]
    url = f'{HUB}/{prefix}{repo}.git/info/lfs/objects/batch'
    hd = {'Authorization': f'Bearer {token}', 'Accept': 'application/vnd.git-lfs+json', 'Content-Type': 'application/vnd.git-lfs+json'}
    st, _, out = req(url, {'operation': 'upload', 'transfers': ['basic', 'multipart'], 'objects': [{'oid': oid, 'size': size}], 'hash_algo': 'sha256'}, hd)
    assert st == 200, (st, out[:300]); obj = json.loads(out)['objects'][0]
    if 'actions' not in obj: print('   already on the hub:', path); return
    up = obj['actions']['upload']; hdr = up.get('header') or {}
    if dry: print('   would upload', path, 'multipart' if 'chunk_size' in hdr else 'single'); return
    if 'chunk_size' in hdr:
        cs = int(hdr['chunk_size']); parts = sorted((int(k), v) for k, v in hdr.items() if k.isdigit()); etags = []
        with open(path, 'rb') as f:
            for n, purl in parts:
                chunk = f.read(cs); st, h, out = req(purl, chunk, {'Content-Type': 'application/octet-stream'}, 'PUT', raw=True)
                assert st in (200, 201), (st, out[:200]); etags.append({'partNumber': n, 'etag': h.get('ETag') or h.get('Etag') or h.get('etag')})
                print(f'   part {n}/{len(parts)} ok', flush=True)
        st, _, out = req(up['href'], {'oid': oid, 'parts': etags}, {'Content-Type': 'application/json'}); assert st in (200, 201), (st, out[:300])
    else:
        with open(path, 'rb') as f: data = f.read()
        h2 = {'Content-Type': 'application/octet-stream'}; h2.update({k: v for k, v in hdr.items() if not k.isdigit()})
        st, _, out = req(up['href'], data, h2, 'PUT', raw=True); assert st in (200, 201), (st, out[:300])
    v = obj['actions'].get('verify')
    if v: st, _, out = req(v['href'], {'oid': oid, 'size': size}, {'Authorization': f'Bearer {token}', 'Content-Type': 'application/vnd.git-lfs+json'}); assert st in (200, 201), (st, out[:300])
    print('   uploaded', path, size, flush=True)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--repo', required=True); ap.add_argument('--type', default='model', choices=['model', 'dataset', 'space'])
    ap.add_argument('--folder', required=True); ap.add_argument('--token', default='/app/local/secrets/hf.token'); ap.add_argument('--message', default='upload'); ap.add_argument('--dry', action='store_true')
    a = ap.parse_args(); token = open(a.token).read().strip(); assert token and '\n' not in token
    files = sorted(os.path.join(dp, f) for dp, _, fs in os.walk(a.folder) for f in fs if not f.startswith('.'))
    ops = [{'key': 'header', 'value': {'summary': a.message, 'description': ''}}]
    for p in files:
        rel = os.path.relpath(p, a.folder).replace(os.sep, '/'); size = os.path.getsize(p)
        if size > 10 * 1024 * 1024 or p.endswith(('.pt', '.npz', '.bin', '.safetensors', '.gz', '.parquet')):
            oid = sha256(p); print(f'LFS {rel} {size}'); lfs_upload(a.repo, a.type, token, p, oid, size, a.dry)
            ops.append({'key': 'lfsFile', 'value': {'path': rel, 'algo': 'sha256', 'oid': oid, 'size': size}})
        else:
            print(f'inline {rel} {size}'); ops.append({'key': 'file', 'value': {'path': rel, 'content': base64.b64encode(open(p, 'rb').read()).decode(), 'encoding': 'base64'}})
    if a.dry: print('dry run: no commit'); return
    prefix = {'model': 'models', 'dataset': 'datasets', 'space': 'spaces'}[a.type]
    body = '\n'.join(json.dumps(o) for o in ops).encode()
    st, _, out = req(f'{HUB}/api/{prefix}/{a.repo}/commit/main', body, {'Authorization': f'Bearer {token}', 'Content-Type': 'application/x-ndjson'}, raw=True)
    print('commit', st, out[:300].decode(errors='replace'))
    assert st in (200, 201)

if __name__ == '__main__': main()
